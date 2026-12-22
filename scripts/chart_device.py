"""Play a battle chart in the running game (issue #20): reading, clock, coordinates and input.

Everything that depends on the device or the camera is here or in two files next to the chart's data:
the profile (--profile, as for step_ctrl.py) and a board file with the tile calibration:

  {
    "ref_size": [1600, 900],
    "views": {
      "normal": {"tiles": [[0,0],[9,0],[9,5],[0,5]], "px": [[..],[..],[..],[..]]},
      "tilted": {"tiles": [...], "px": [...], "exact": {"4,3": [750, 378]}}
    },
    "names": {"Saileach": "琴柳"},
    "tokens": ["stone"],
    "recovery": 0.25,
    "unit_recovery": {"ウルピスフォリア": 1.15}
  }

normal = nothing selected (used to tap units), tilted = while a card is selected (used to place).
Four or more tiles give the perspective; "exact" overrides single tiles, e.g. high ground, which the
flat perspective puts too low. `names` maps chart names to the names in roster.json. `tokens` are
summons and devices whose retreat does not free a deployment slot. `recovery` is the cost recovery of the
stage or contract (1 = 1 per second, 0.25 = -75%), `unit_recovery` what units on the field multiply it by.
"""

from __future__ import annotations

import time
from dataclasses import replace
from typing import Any, Callable, Mapping

import cv2
import numpy as np

from ak_backend import GameBackend
from ak_window import precise_sleep_ms
from battle_clock import START_ERR, BarClock, BattleClock, SpawnMarks, watchable
from chart import FPS, Chart, Observation, Sighting, enemies, parse_delay, scenes as scenes_of
from chart_ops import Method, OpFailed, Ops, WaitTimeout
from scene_match import Scenes, grey, save_run
from state_detect import detect_state, hud_config, to_ref

SWIPE = 230.0  # facing swipe, in ref pixels
CARD_Y = 820.0 / 900.0
# Fixed places while a unit panel is open (the camera centres on the unit). JP 1600x900, CC 920 runs;
# override with "buttons" in the profile.
PANEL_BUTTONS = {
    "skill_btn": [1036 / 1600, 486 / 900],
    "retreat_btn": [755 / 1600, 285 / 900],
    "close_panel": [1550 / 1600, 250 / 900],
}
# The lime READY plate under the skill button, in 1600x900. Its place depends on the stage's camera (centre
# (1042, 576) in CC 920, (1099, 609) in BD-1), so it is searched for and the button is found from it.
READY_AREA = (900, 490, 1280, 690)
READY_SIZE = ((110, 210), (30, 75))  # width and height
READY_TO_BUTTON = (-8, -93)
# The cost bar itself, in 1600x900 pixels (x0, y0, x1, y1). cost_bar.py searches a wider box that also holds
# a piece of the map, which can win over the bar. Measured on 6 recordings of CC 920 (MuMu, 1600x900): a full
# bar is 155.8 px; its first 4.8 px are hidden and its end is off the screen; below zero cost it runs at half speed.
# Override with "chart_clock" in the profile. "use_bar": false when the recovery is unknown.
CHART_CLOCK = {"bar": [1449, 676, 1600, 681], "px_per_tick": 5.194, "px0": -4.8, "negative": 0.5, "frame_exact": True,
               "use_bar": True}
UNIT_RECOVERY = {"ウルピスフォリア": 1.1}  # talent, from the game data; 1.15 with module Y stage 3
VIEW_SETTLE_MS = 600.0  # the camera still moves this long after a selection
RESUME_RETRY_S = 0.5  # still paused this long after the resume tap: the tap was lost


class Board:
    def __init__(self, data: Mapping[str, Any]) -> None:
        self.ref_w, self.ref_h = data["ref_size"]
        size = (self.ref_w, self.ref_h)
        if not all(type(n) is int and n > 0 for n in size):
            raise ValueError("ref_size must be [width, height] in pixels")
        self.names: dict[str, str] = dict(data.get("names", {}))
        self.tokens = set(data.get("tokens", []))
        self.recovery = float(data.get("recovery", 1.0))
        self.unit_recovery: dict[str, float] = {**UNIT_RECOVERY, **data.get("unit_recovery", {})}
        if self.recovery <= 0 or min(self.unit_recovery.values()) <= 0:
            raise ValueError("board: recovery must be positive")
        self._h: dict[str, np.ndarray] = {}
        self._exact: dict[str, dict[tuple[int, int], tuple[float, float]]] = {}
        for view in ("normal", "tilted"):
            v = data["views"][view]
            tiles, px = np.array(v["tiles"], np.float64), np.array(v["px"], np.float64)
            # Reject the unfinished onboarding template before connecting to a device.
            if (data.get("calibrated") is False or v.get("calibrated") is False
                    or px.ndim != 2 or px.shape[1] != 2 or len(px) < 4
                    or not ((px >= 0) & (px < size)).all()
                    or len(np.unique(px, axis=0)) != len(px)
                    or np.linalg.matrix_rank(px - px[0]) < 2):
                raise ValueError(f"{view}: fill px with at least four non-collinear points inside ref_size")
            if (tiles.shape != px.shape or not np.isfinite(tiles).all() or (tiles < 0).any()
                    or len(np.unique(tiles, axis=0)) != len(tiles)):
                raise ValueError(f"{view}: give a unique tile for each point")
            h, _ = cv2.findHomography(tiles, px)
            if h is None or not np.isfinite(h).all() or np.linalg.matrix_rank(h) < 3:
                raise ValueError(f"board view {view}: the tiles must not lie on one line")
            self._h[view] = h
            self._exact[view] = {tuple(int(n) for n in k.split(",")): tuple(p) for k, p in v.get("exact", {}).items()}  # type: ignore[misc]

    def locate(self, pos: Any, view: str) -> tuple[float, float]:
        """Tile -> position relative to the frame (0..1), the same at any resolution."""
        c, r = pos
        if (c, r) in self._exact[view]:
            x, y = self._exact[view][(c, r)]
        else:
            x, y, w = self._h[view] @ np.array([c, r, 1.0])
            x, y = x / w, y / w
        rx, ry = float(x) / self.ref_w, float(y) / self.ref_h
        if not (0 <= rx < 1 and 0 <= ry < 1):
            raise OpFailed(f"tile {list(pos)} is off the screen in the {view} view")
        return rx, ry


def bar_width(frame: np.ndarray, box: Any) -> int | None:
    """Width of the cost bar's white part (RGB, 1600x900), also while the screen is dimmed."""
    x0, y0, x1, y1 = box
    row = frame[y0:y1, x0:x1, :3].min(axis=2).mean(axis=0)
    peak = float(row[:5].max())
    if peak < 110:  # empty bar: only the dark, even track
        return 0 if row.max() < 110 and row.max() - row.min() < 40 else None
    on = row > 0.6 * peak
    on[0] = True  # the edge pixel is only partly lit
    width = len(on) if on.all() else int(np.argmin(on))
    return None if on[width + 2:].any() else width


def panel_state(frame: np.ndarray) -> dict[str, Any]:
    """Is a unit panel open, and does its skill button say READY? (RGB, 1600x900)"""
    strip = frame[407:422, :60].astype(np.int16)  # the blue HP line starts at the screen edge
    blue = (strip[..., 2] > 140) & (strip[..., 2] - strip[..., 0] > 90)
    x0, y0, x1, y1 = READY_AREA
    lab = frame[y0:y1, x0:x1].astype(np.int16)
    r, g, b = lab[..., 0], lab[..., 1], lab[..., 2]
    lime = (g > 170) & (r > 100) & (b < 120) & (g >= r)
    # The word READY is dark: closing the gaps makes the plate one piece.
    piece = cv2.morphologyEx(lime.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    _, _, stats, centres = cv2.connectedComponentsWithStats(piece)
    (w0, w1), (h0, h1) = READY_SIZE
    plates = [c for (_, _, w, h, area), c in zip(stats[1:], centres[1:]) if w0 <= w <= w1 and h0 <= h <= h1 and area > 0.6 * w * h]
    button = None
    if len(plates) == 1:
        button = [(x0 + float(plates[0][0]) + READY_TO_BUTTON[0]) / 1600, (y0 + float(plates[0][1]) + READY_TO_BUTTON[1]) / 900]
    return {"panel_open": bool(blue.mean(axis=1).max() > 0.9), "skill_ready": button is not None, "skill_btn": button}


def clock_config(cfg: dict[str, Any]) -> dict[str, Any]:
    return {**CHART_CLOCK, **(cfg.get("profile") or {}).get("chart_clock", {})}


def screen_reader(cfg: dict[str, Any], roster: Any) -> Callable[[np.ndarray, bool], dict[str, Any]]:
    """state_detect's numbers plus bar_width, panel_open, skill_ready and, with hand=True, named cards."""
    hud = hud_config(cfg.get("profile"))
    box = clock_config(cfg)["bar"]

    def read(frame: np.ndarray, hand: bool) -> dict[str, Any]:
        fields = {"cost", "enemies", "life", "deploy_left", "speed"} | ({"cards"} if hand else set())
        st = detect_state(frame, cfg.get("profile"), fields=fields)
        ref = to_ref(frame, hud)
        st["bar_width"] = None if st.get("cost") == 99 else bar_width(ref, box)  # at 99 the bar stands still
        st.update(panel_state(ref))
        if hand and st.get("cards"):
            from squad_roster import name_cards

            st["cards"] = name_cards(frame, st["cards"], roster)
        return st

    return read


class DeviceOps(Ops):
    def __init__(self, be: GameBackend, cfg: dict[str, Any], board: Board, reader: Callable[[Any, bool], dict[str, Any]],
                 start_time: float = 0.0, units: Mapping[str, list[int]] | None = None, marks: SpawnMarks | None = None,
                 scenes: Scenes | None = None, record_to: str | None = None,
                 wall: Callable[[], float] = time.perf_counter, sleep_ms: Callable[[float], None] = precise_sleep_ms) -> None:
        """`units`: tiles of units already deployed when the chart starts. `record_to`: folder for record()."""
        self.scenes, self.record_to = scenes or Scenes(), record_to
        self.frame: np.ndarray | None = None  # the last capture
        self.fresh = False  # selected, and the camera may still move
        self.last_match: tuple[int, int] | None = None  # (game frame of the scene, small steps since)
        self.be, self.cfg, self.board, self.reader = be, cfg, board, reader
        self.wall, self.sleep_ms = wall, sleep_ms
        clock = clock_config(cfg)
        box = clock["bar"]
        bar = BarClock(clock["px_per_tick"], clock["frame_exact"], recovery=board.recovery, negative=clock["negative"],
                       px0=clock["px0"], px_max=box[2] - box[0]) if clock["use_bar"] else None
        # A start time given by hand is only good to half a second; the bar or a mark sets it right.
        self.clock = BattleClock(start_time, 0.5 if start_time else START_ERR, bar, marks)
        self.where: dict[str, list[int]] = dict(units or {})
        self.selected: tuple[str, str, tuple[int, int] | None] | None = None  # ("card" | "unit", name, tile)
        self.card_rel: tuple[float, float] | None = None
        self.buttons = {**PANEL_BUTTONS, **cfg["buttons"]}

    # -- reading
    def _read(self, hand: bool = False) -> dict[str, Any]:
        frame = self.be.capture_full()
        now = self.wall()
        self.frame = frame
        st = self.reader(frame, hand)
        marks = self.clock.marks
        if self.clock.bar:
            self.clock.bar.set_scale(float(np.prod([f for n, f in self.board.unit_recovery.items() if n in self.where])))
        self.clock.update(now, st, marks.energies(frame) if marks and watchable(st) else None)
        return st

    def _watch(self, ms: float) -> dict[str, Any]:
        """Wait with open eyes: the clock has to see when the battle stops or changes speed."""
        end = self.wall() + ms / 1000
        while True:
            st = self._read()
            if self.wall() >= end:
                return st

    def _observation(self, st: dict[str, Any]) -> Observation:
        t, err = self.clock.read()
        ready: dict[str, bool] = {}
        if self.selected and self.selected[0] == "unit" and st.get("panel_open"):
            ready[self.selected[1]] = bool(st.get("skill_ready"))
        return Observation(
            time=t, time_err=err, dp=st.get("cost"), killed=(st.get("enemies") or [None])[0], life=st.get("life"),
            deploy_left=st.get("deploy_left"), ready=ready, field_units=frozenset(self.where),
            in_battle=st.get("scene") in ("battle_running", "battle_paused"),
            seen={k: Sighting(missed=True) if s is None else Sighting(*s) for k, s in self.clock.seen().items()},
            done={k: Sighting(*s) for k, s in self.clock.since().items()},
        )

    def _settled(self, hand: bool = False) -> dict[str, Any]:
        """A paused frame; an effect over the HUD can hide it or the cost bar for a moment."""
        st = self._read(hand)
        for _ in range(3):
            if st.get("scene") == "battle_paused" and st.get("bar_width") is not None:
                break
            self.sleep_ms(60.0)
            st = self._read(hand)
        return st

    def observe(self) -> Observation:
        st = self._settled()
        if st.get("scene") == "battle_running":
            raise RuntimeError("the battle must be paused")
        return self._observation(st)

    # -- input
    def _tap(self, rel: Any) -> None:
        self.be.click_rel(rel[0], rel[1], hold_ms=self.cfg["hold_ms"])

    def _toggle_pause(self) -> None:
        self.clock.touch(self.wall())
        self._tap(self.buttons["pause_btn"])

    def _pause(self) -> dict[str, Any]:
        self._toggle_pause()
        st = self._watch(120.0)
        if st.get("scene") == "battle_running":  # the tap was lost
            self._toggle_pause()
            st = self._watch(120.0)
            if st.get("scene") == "battle_running":
                raise RuntimeError("could not pause the battle")
        return st

    def _set_speed(self, want: str) -> None:
        for _ in range(3):
            speed = self._read().get("speed")
            if speed == want:
                return
            if speed in ("1x", "2x"):
                self._tap(self.buttons["speed_btn"])
            self.sleep_ms(120.0)
        if self._read().get("speed") != want:
            raise OpFailed(f"could not set the speed to {want}")

    # -- moving on
    def advance(self, method: Method, stop_at: float | None, should_stop: Callable[[Observation], bool] | None,
                timeout_s: float) -> Observation:
        if not method.needs_selection:
            self._set_speed("2x" if method.name == "fast" else "1x")
        if method.pulse:
            return self._observation(self._pulse(method.step))
        self._toggle_pause()
        start = resumed = self.wall()
        while True:
            st = self._read()
            obs = self._observation(st)
            now = self.wall()
            if not obs.in_battle:
                # One frame can be covered by an effect; the pause button is not pressed on other screens.
                self.sleep_ms(60.0)
                obs = self._observation(self._read())
                if not obs.in_battle:
                    return obs
            if st.get("scene") == "battle_paused":
                if now - resumed > RESUME_RETRY_S:
                    self._toggle_pause()
                    resumed = now
            elif ((stop_at is not None and (self.clock.lost or (obs.time is not None and obs.time >= stop_at - 1e-6)))
                    or (should_stop is not None and should_stop(obs))):
                break
            if now - start > timeout_s:
                if st.get("scene") == "battle_running":
                    self._pause()
                raise WaitTimeout
        self._pause()
        return self.observe()

    def _pulse(self, step: float) -> dict[str, Any]:
        """Resume and pause again `step` game frames later, with something selected (0.2x)."""
        begin, before = self.wall(), self.clock.run.raw
        self._toggle_pause()
        rest = step / (FPS * 0.2) - (self.wall() - begin)  # from tap to tap
        if rest > 0:
            self.sleep_ms(rest * 1000)
        between = self.wall() - begin
        self._toggle_pause()
        self._watch(120.0)
        if self.last_match:
            self.last_match = self.last_match[0], self.last_match[1] + 1
        if self.clock.run.raw == before:  # over before the first look
            self.clock.run.add_unseen(between * 0.2, 0.02)
        st = self._settled()
        return self._pause() if st.get("scene") == "battle_running" else st

    # -- the picture
    def look(self, step: Mapping[str, Any]) -> Observation:
        if self.fresh:
            self.sleep_ms(VIEW_SETTLE_MS)
            self.fresh = False
        st = self._settled()
        if st.get("scene") == "battle_running":
            raise RuntimeError("the battle must be paused")
        name = step["after_match"][0]
        n = self.scenes.match(name, self.frame)  # type: ignore[arg-type]
        if n is not None and self.last_match is not None:
            before, steps = self.last_match
            if not 0 <= n - before <= max(1, steps):  # time does not run back or jump: a look-alike
                n = None
        obs = self._observation(st)
        if n is None:
            return obs
        self.last_match = n, 0
        return replace(obs, matched={name: Sighting(n / FPS)})

    def knows(self, step: Mapping[str, Any]) -> bool:
        return step["after_match"][0] in self.scenes.names

    def record(self, step: Mapping[str, Any], method: Method, steps: int) -> None:
        if self.record_to is None:
            raise ValueError("record_to is not set")
        self.sleep_ms(VIEW_SETTLE_MS)
        greys, times = [], []
        for i in range(steps + 1):
            if i:
                self.advance(method, None, None, 0.0)
            obs = self._observation(self._settled())
            if not obs.in_battle:
                break
            greys.append(grey(self.frame))  # type: ignore[arg-type]
            times.append(obs.time)
        save_run(self.record_to, greys, {"scene": step["after_match"][0], "around": step["around"], "times": times,
                                         "select": selection(step)})
        self.release()

    # -- selecting
    def _tile_of(self, step: Mapping[str, Any]) -> list[int]:
        pos = step.get("pos") or self.where.get(step["name"])
        if pos is None:
            raise OpFailed(f"{step['name']} is not known to be on the field")
        return list(pos)

    def _key(self, step: Mapping[str, Any]) -> tuple[str, str, tuple[int, int] | None]:
        if step["op"] == "deploy":
            return ("card", step["name"], None)
        return ("unit", step["name"], tuple(self._tile_of(step)))  # type: ignore[return-value]

    def is_prepared(self, step: Mapping[str, Any]) -> bool:
        if step["op"] != "deploy" and "pos" not in step and step["name"] not in self.where:
            return False
        return self.selected == self._key(step)

    def find_card(self, name: str, need_ready: bool) -> dict[str, Any]:
        """The card in the hand, by its picture: the order in the hand does not matter."""
        shown = self.board.names.get(name, name)
        cards = self._settled(hand=True).get("cards") or []
        found = [c for c in cards if c.get("name") == shown and c.get("sure", True)]
        if not found:
            raise OpFailed(f"no card of {name} recognised in the hand ({len(cards)} cards)")
        if len(found) > 1:
            raise OpFailed(f"{len(found)} cards look like {name}")
        if need_ready and found[0].get("ready") is False:
            raise OpFailed(f"the card of {name} is not ready")
        return found[0]

    def prepare(self, step: Mapping[str, Any], now: bool) -> Observation:
        self.release()
        key = self._key(step)
        if key[0] == "card":
            card = self.find_card(step["name"], need_ready=now)
            self.card_rel = (card["x"] / self.board.ref_w, CARD_Y)
            self._tap(self.card_rel)
            self.sleep_ms(250.0)
        else:
            # A deployed unit cannot be selected while paused: resume, tap it, pause.
            target = self.board.locate(key[2], "normal")
            self._toggle_pause()
            self._read()
            self._tap(target)
            self._watch(80.0)
            self._pause()
            self.sleep_ms(200.0)
        self.selected = key
        self.fresh, self.last_match = True, None
        st = self._settled()
        # The speed icon is often unreadable while something is selected; 1x / 2x means nothing is.
        if st.get("speed") in ("1x", "2x") and not st.get("panel_open"):
            raise OpFailed(f"{step['name']} could not be selected")
        return self._observation(st)

    def release(self) -> None:
        if self.selected is not None:
            self._tap(self.buttons["close_panel"])
            self.sleep_ms(250.0)
            self.selected = None

    # -- acting (paused all the time)
    def commit(self, step: Mapping[str, Any]) -> None:
        name = step["name"]
        before = self._settled()
        if step["op"] == "deploy":
            assert self.card_rel is not None
            x, y = self.board.locate(step["pos"], "tilted")
            self.be.drag_rel(*self.card_rel, x, y, duration_ms=450.0)
            self.sleep_ms(280.0)
            if "facing" in step:
                dx, dy = {"right": (1, 0), "left": (-1, 0), "up": (0, -1), "down": (0, 1)}[step["facing"]]
                ex = min(0.999, max(0.001, x + dx * SWIPE / self.board.ref_w))
                ey = min(0.999, max(0.001, y + dy * SWIPE / self.board.ref_h))
                self.be.drag_rel(x, y, ex, ey, duration_ms=250.0)
                self.sleep_ms(280.0)
            after = self._settled()
            self._confirm("deploy", [_dropped(before, after, "deploy_left"), _dropped(before, after, "cost")])
            self.where[name] = list(step["pos"])
        elif step["op"] == "skill":
            if not before.get("skill_ready"):
                raise OpFailed(f"the skill of {name} is not ready")
            self._tap(before.get("skill_btn") or self.buttons["skill_btn"])  # pressed while paused it fires when the battle resumes
            self.sleep_ms(300.0)
            self._confirm("skill", [_closed(self._settled())])
        else:
            self._tap(self.buttons["retreat_btn"])
            self.sleep_ms(350.0)
            after = self._settled()
            self._confirm("retreat", [_closed(after) if name in self.board.tokens else _dropped(after, before, "deploy_left")])
            if self.where.get(name) == self._tile_of(step):
                self.where.pop(name, None)
        self.selected = None
        self.clock.note(step["id"])

    @staticmethod
    def _confirm(what: str, signs: list[bool | None]) -> None:
        if True in signs:
            return
        raise OpFailed(f"{what}: " + ("nothing changed on screen" if False in signs else "the result could not be read"))


def _dropped(before: dict[str, Any], after: dict[str, Any], key: str) -> bool | None:
    a, b = before.get(key), after.get(key)
    return None if a is None or b is None else b < a


def _closed(st: dict[str, Any]) -> bool | None:
    """The panel is gone: the press was accepted."""
    if st.get("panel_open") or st.get("speed") == "slow":
        return False
    return True if st.get("speed") in ("1x", "2x") else None


def missing_marks(chart: Chart, marks: SpawnMarks | None) -> list[str]:
    """Enemies the chart waits for that the marks file does not know."""
    return [n for n in enemies(chart) if marks is None or n not in marks.names]


def selection(step: Mapping[str, Any]) -> dict[str, Any]:
    """What decides the camera of a prepared step: any card, or one unit."""
    return {"card": True} if step["op"] == "deploy" else {"unit": step["name"]}


def scene_problems(chart: Chart, scenes: Scenes | None) -> list[str]:
    """after_match steps that the scenes file cannot serve."""
    out = [f"no scene named {n} (--scenes)" for n in scenes_of(chart) if scenes is None or n not in scenes.names]
    for s in chart.steps:
        if "after_match" not in s or scenes is None or s["after_match"][0] not in scenes.names:
            continue
        name, delay = s["after_match"]
        frame, (first, last) = parse_delay(delay) * FPS, scenes.span(name)
        if abs(frame - round(frame)) > 1e-3 or not first <= round(frame) <= last:
            out.append(f"{s['id']}: the scene {name} shows the frames {first}..{last}, not {frame:g}")
        if scenes.select(name) not in ({}, selection(s)):
            out.append(f"{s['id']}: the scene {name} was recorded with another selection ({scenes.select(name)})")
    return out


def rehearse(chart: Chart, ops: DeviceOps) -> dict[str, Any]:
    """Read one frame and resolve every tile and the visible cards; never touches the game."""
    problems: list[str] = []
    st = ops._settled(hand=True)
    if st.get("scene") != "battle_paused":
        problems.append(f"the battle must be paused (scene={st.get('scene')})")
    problems += [f"no mark named {n} (--marks)" for n in missing_marks(chart, ops.clock.marks)]
    problems += scene_problems(chart, ops.scenes)
    tiles = {}
    for s in chart.steps:
        if "pos" in s:
            try:
                tiles[s["id"]] = {v: [round(n, 4) for n in ops.board.locate(s["pos"], v)] for v in ("normal", "tilted")}
            except OpFailed as e:
                problems.append(f"{s['id']}: {e}")
    hand = [{k: c.get(k) for k in ("name", "sure", "ready", "x")} for c in st.get("cards") or []]
    names = {ops.board.names.get(s["name"], s["name"]) for s in chart.steps if s["op"] == "deploy"}
    missing = sorted(names - {c["name"] for c in hand if c["sure"]})
    return {"status": "dry_run", "problems": problems, "tiles": tiles, "hand": hand, "not_in_hand": missing,
            "time": ops.clock.read()[0]}
