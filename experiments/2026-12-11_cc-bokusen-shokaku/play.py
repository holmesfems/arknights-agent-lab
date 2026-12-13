"""Deterministic game-time replay runner for CC Bokusen-shokaku (MuMu 1600x900).

Usage:
  python experiments/2026-12-11_cc-bokusen-shokaku/play.py run.yaml [--start|--retry] [--from ID] [--to ID]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(r"G:/Videos/an39_risei2/riseiCalculator/git/arknights-agent-lab")
sys.path.insert(0, str(ROOT / "scripts"))

import cv2
from ak_backend import open_backend
import state_detect
import card_timer
import gauge

PAUSE_XY = (1512, 58)
SKILL_XY = (1036, 486)
RETREAT_XY = (755, 285)
CLOSE_PANEL_XY = (1550, 250)
SPEED_MULT = {"paused": 0.0, "slow": 0.2, "1x": 1.0, "2x": 2.0}
CARD_RIGHT_X = 1546   # cost-icon x of the rightmost deploy card
CARD_PITCH = 145.5    # distance between neighbouring cards
# The label under the skill button in the unit panel: a lime-green "READY" plate when the skill can
# be used, a dark plate with "笞｡ SP/max" otherwise (frames from the OBS recording of Run 50).
SKILL_LABEL_BOX = (970, 552, 1115, 600)   # x0, y0, x1, y1
SKILL_READY_MIN = 0.3                      # share of lime pixels: READY ~0.44-0.47; not ready up to ~0.2 (lightning icon, effects)


def skill_ready(frame) -> bool:
    """True when the open unit panel shows READY on the skill button (frame is RGB, 1600x900)."""
    x0, y0, x1, y1 = SKILL_LABEL_BOX
    lab = frame[y0:y1, x0:x1].astype("int16")
    r, g, b = lab[..., 0], lab[..., 1], lab[..., 2]
    # The plate is yellow-green: live capture (201, 235, 70), OBS (190, 235, 60). Red is close to green,
    # so test brightness and low blue rather than a green lead (Run 51 missed every READY that way).
    lime = (g > 170) & (r > 100) & (b < 120) & (g >= r)
    return float(lime.mean()) >= SKILL_READY_MIN


def load_plan(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml  # type: ignore
        return yaml.safe_load(text)
    except ImportError:
        return json.loads(text)


class Runner:
    # Game clock: a deploy card's redeploy countdown, logged after every step
    # (plan "clock": {"card": index from the left, "offset": s}).
    # clock_offset is added to every timer target (our full redeploy time minus the video's).
    clock: dict[str, Any] | None = None
    clock_offset = 0.0

    def __init__(self, profile_path: Path, out_dir: Path):
        self.cfg = json.loads(profile_path.read_text(encoding="utf-8"))
        self.be = open_backend(self.cfg)
        self.W, self.H = self.be.get_size()
        self.out_dir = out_dir
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.game_t = 0.0
        self.log_rows: list[dict[str, Any]] = []
        self.alerts: list[dict[str, Any]] = []

    def close(self) -> None:
        self.be.close()

    def rel(self, x: float, y: float) -> tuple[float, float]:
        return x / self.W, y / self.H

    def tap(self, x: float, y: float, hold: int = 18) -> None:
        self.be.click_rel(*self.rel(x, y), hold_ms=hold, force=True)

    def drag(self, x0: float, y0: float, x1: float, y1: float, ms: int = 600) -> None:
        self.be.drag_rel(
            *self.rel(x0, y0), *self.rel(x1, y1),
            duration_ms=ms, force=True, start_hold_ms=150, end_hold_ms=300,
        )

    def frame(self):
        return self.be.capture_full()

    def state(self, f=None) -> dict[str, Any]:
        if f is None:
            f = self.frame()
        return self.read_battle_state(f, with_cards=True)

    def read_battle_state(self, f, *, with_cards):
        result = state_detect.detect_state(f, self.cfg, with_cards=with_cards)
        # Closure can borrow DP. The digit OCR filters out the short minus sign.
        cost = result.get("cost")
        if isinstance(cost, int) and 0 < cost < 10 and f.shape[:2] == (900, 1600):
            # Narrow digit 1 shifts the minus ~5 px right. Sample the
            # intersection of the sign positions for 1 and 2..5.
            strip = f[633:655, 1521:1538, :3].min(axis=2) > 175
            if (strip[7:15].mean(axis=1) > .85).sum() >= 2 and strip[:5].mean() < .15 and strip[-5:].mean() < .15:
                result["cost"] = -cost
        return result

    def shot(self, name: str, f=None, scale: float = 0.5) -> dict[str, Any]:
        if f is None:
            f = self.frame()
        g = cv2.resize(f, None, fx=scale, fy=scale)
        cv2.imwrite(
            str(self.out_dir / f"{name}.jpg"),
            cv2.cvtColor(g, cv2.COLOR_RGB2BGR),
            [cv2.IMWRITE_JPEG_QUALITY, 85],
        )
        s = self.state(f)
        s_clean = {k: v for k, v in s.items() if k != "cards"}
        s_clean["game_t"] = round(self.game_t, 2)
        return s_clean

    def ensure_paused(self, timeout_s: float = 60.0) -> dict[str, Any]:
        t0 = time.time()
        while time.time() - t0 < timeout_s:
            s = self.state()
            if s.get("scene") == "battle_paused":
                return s
            if s.get("scene") == "battle_running":
                for _ in range(40):
                    self.tap(*PAUSE_XY)
                    time.sleep(0.32)
                    s2 = self.state()
                    if s2.get("scene") == "battle_paused":
                        return s2
                break
            time.sleep(0.05)
        return self.state()

    def start_battle(self, mode: str) -> dict[str, Any]:
        if mode == "start":
            self.tap(1380, 650)
        elif mode == "retry":
            self.tap(*CLOSE_PANEL_XY)
            time.sleep(0.25)
            self.tap(95, 65)
            time.sleep(0.6)
            self.tap(800, 420)
        self.game_t = 0.0
        return self.ensure_paused()

    def run_ms(self, ms: int, speed_mult: float = 1.0) -> dict[str, Any]:
        self.tap(*PAUSE_XY)
        time.sleep(ms / 1000.0)
        self.tap(*PAUSE_XY)
        time.sleep(0.3)
        self.game_t += (ms / 1000.0) * speed_mult
        st = self.state()
        if st.get("scene") == "battle_running":
            # A delayed pause overlay can appear after the first capture.
            time.sleep(.2)
            st = self.state()
        return st

    def timer_target(self, cond: dict[str, Any]) -> float:
        return float(cond["le"]) + self.clock_offset

    @staticmethod
    def card_x_of(st: dict[str, Any], spec: dict[str, Any]) -> int | None:
        """x of the clock card: spec["card"] is its index from the left (cards are right-aligned, so
        their x shifts when the hand grows or shrinks; a negative index counts from the right, which
        stays put while 0-cost cards come and go on the left); spec["card_x"] pins a fixed x instead."""
        if "card_x" in spec:
            return int(spec["card_x"])
        i = int(spec.get("card", 0))
        if i < 0:
            # Right-aligned hand with a fixed pitch: no need to detect every card (a highlighted card
            # was missed in Run 37, which shifted the index onto the wrong card).
            return round(CARD_RIGHT_X - (-i - 1) * CARD_PITCH)
        cards = st.get("cards") or []
        return int(cards[i]["x"]) if i < len(cards) else None

    def read_clock(self, st: dict[str, Any], frame, spec: dict[str, Any]) -> float | None:
        # spec["cost"]: find the card by its cost label (template timer_digits/cost_<cost>.png);
        # robust to cards coming and going on either side.
        x = card_timer.find_card(frame, str(spec["cost"])) if "cost" in spec else self.card_x_of(st, spec)
        return card_timer.read_timer(frame, x) if x is not None else None

    def add_timer(self, st: dict[str, Any], frame, condition: dict[str, Any]) -> dict[str, Any]:
        """Put the countdown of the condition's card into st["timer"] (None if unreadable)."""
        if "timer" in condition:
            st["timer"] = self.read_clock(st, frame, condition["timer"])
        if "bar" in condition:
            # The red bar at the top: the stage's own clock (38 s fill, 2 s drain per cycle). Enemy
            # spawns follow it, so it is the steadiest clock for "when the frogs arrive".
            try:
                v = float(gauge.read_fill(frame, int(condition["bar"]["cycle"])))
                st["bar"] = round(v, 2) if v == v else None
            except Exception:
                st["bar"] = None
        if "skill_ready" in condition:
            st["skill_ready"] = skill_ready(frame)
        return st

    def matches(self, st, condition):
        en = st.get("enemies")
        values = {"cost": st.get("cost"), "deploy_left": st.get("deploy_left"),
                  "enemies": en[0] if isinstance(en, list) and len(en) == 2 else None}
        for key, target in condition.items():
            if key == "skill_ready":
                if st.get("skill_ready") is not True:
                    return False
                continue
            if key == "bar":
                b = st.get("bar")
                ge = float(target["ge"])
                if not isinstance(b, float) or b < ge or b > ge + float(target.get("window", 6)):
                    return False
                continue
            if key == "timer":
                t = st.get("timer")
                if t is None and target.get("ready"):
                    continue   # waiting for a card to come off cooldown: no countdown left = ready
                le = self.timer_target(target)
                # Far below the target is a misread (a 100+ countdown does not fit the ring and reads
                # as e.g. "1.0"), not a real arrival: a running countdown is seen just below the target.
                if not isinstance(t, float) or t > le or t < le - float(target.get("window", 8)):
                    return False
                continue
            actual = values[key]
            if not isinstance(actual, int):
                return False
            if (actual != target if key == "deploy_left" else actual < target):
                return False
        return True

    @staticmethod
    def panel_visible(frame):
        # The speed icon is often unreadable even when selected. Check the
        # cyan HP line at the left of the operator panel independently.
        h, w = frame.shape[:2]
        strip = frame[round(.452*h):round(.469*h), :w//4].astype("int16")
        blue = (strip[:,:,2] > 140) & (strip[:,:,2]-strip[:,:,0] > 90)
        return blue.mean(axis=1).max() > .15

    def wait_condition(self, step, condition, selected=False):
        if not condition or not condition.keys() <= {"cost", "enemies", "deploy_left", "timer", "bar", "skill_ready"}:
            raise ValueError(f"invalid condition {condition}")
        if "timer" in condition and not {"le", "drop"} & condition["timer"].keys():
            raise ValueError("timer condition needs le or drop (and card, card_x or cost)")
        timeout = float(step.get("timeout", 35))
        minimum = int(step.get("min_ms", 0))/1000
        stable = int(step.get("stable_frames", 2 if selected else 1))
        if stable < 1 or not 0 <= minimum < timeout:
            raise ValueError("invalid wait limits")
        if selected:
            before = self.state()
            if before.get("scene") != "battle_paused":
                return before, "selection requires a paused battle"
            self.select_unit(int(step["x"]), int(step["y"]))
        frame = self.frame()
        st = self.add_timer(self.state(frame), frame, condition)
        if st.get("scene") != "battle_paused" or st.get("life") == 0:
            return st, "wait requires a paused battle"
        if selected and not self.panel_visible(frame):
            return st, "unit panel not detected"
        timer_before = st.get("timer")
        if "timer" in condition and "le" not in condition["timer"]:
            # Relative wait: "drop" game seconds from now, read on the clock card. For timings tied to
            # the previous action (a unit must leave ~2 s after it was deployed), not to the wave.
            if not isinstance(timer_before, float):
                return st, "clock unreadable for a relative wait"
            le = timer_before - float(condition["timer"]["drop"]) - self.clock_offset
            condition = {**condition, "timer": {**condition["timer"], "le": round(le, 2)}}
        start = time.monotonic()
        # An event may already have happened while the panel was opening.
        hits = 0
        running = False
        last_raw_bar = st.get("bar")
        reason = "condition timeout"
        while time.monotonic()-start < timeout:
            elapsed = time.monotonic()-start
            if st.get("scene") not in ("battle_running", "battle_paused") or st.get("life") == 0:
                reason = "battle exited during wait"
                break
            if selected and not self.panel_visible(frame):
                reason = "lost selected unit"
                break
            if elapsed >= minimum and self.matches(st, condition):
                hits += 1
                if hits >= stable:
                    reason = None
                    break
            else:
                hits = 0
                if not running:
                    self.tap(*PAUSE_XY)
                    running = True
                    start = time.monotonic()
            time.sleep(.035 if selected else .08)
            frame = self.frame()
            prev_timer = st.get("timer")
            st = self.add_timer(self.read_battle_state(frame, with_cards="timer" in condition),
                                frame, condition)
            # The bar drains for 2 s at the end of each cycle, sweeping back through every value: only
            # a filling (non-decreasing) reading counts.
            raw_bar = st.get("bar")
            if isinstance(last_raw_bar, float) and isinstance(raw_bar, float) and raw_bar < last_raw_bar - 0.3:
                st["bar"] = None
            if isinstance(raw_bar, float):
                last_raw_bar = raw_bar
            # A countdown cannot drop seconds between two polls: treat such a jump as a misread.
            if isinstance(prev_timer, float) and isinstance(st.get("timer"), float) and st["timer"] < prev_timer - 2:
                st["timer"] = None
        elapsed = time.monotonic()-start if running else 0
        if running:
            if st.get("scene") == "battle_running":
                self.tap(*PAUSE_XY)
                time.sleep(.3)
            self.game_t += elapsed * (.2 if selected else 2 if st.get("speed") == "2x" else 1)
        frame = self.frame()
        st = self.add_timer(self.state(frame), frame, condition)
        self.wait_log = {"waited": round(elapsed, 3), "condition": condition,
                         "observed": {k: st.get(k) for k in condition}}
        if "timer" in condition:
            target = self.timer_target(condition["timer"])
            self.wait_log["timer_target"] = round(target, 2)
            if not running and isinstance(timer_before, float) and self.matches(st, condition):
                # Already past the target when the wait began: we are this many game seconds late.
                self.wait_log["late_s"] = round(target - timer_before, 2)
        if st.get("scene") != "battle_paused" or st.get("life") == 0:
            reason = reason or "pause not confirmed"
        elif selected and not self.panel_visible(frame):
            reason = "lost selected unit after pause"
        elif not self.matches(st, condition):
            reason = reason or "condition changed during pause"
        return st, reason

    def select_unit(self, x: int, y: int) -> dict[str, Any]:
        self.tap(*PAUSE_XY)
        time.sleep(0.03)
        self.tap(x, y)
        time.sleep(0.08)
        self.tap(*PAUSE_XY)
        time.sleep(0.3)
        self.game_t += 0.11
        return self.state()

    def do_deploy(self, step: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        before = self.state()
        cx = int(step["card_x"])
        if "card_cost" in step:
            # Find the card by its cost label: a fixed x picks the wrong card when the hand changes
            # (Run 40 deployed another card in Bagpipe's place after Silver Ash's card came back).
            found = card_timer.find_card(self.frame(), str(step["card_cost"]))
            if found is not None:
                cx = found
        tx, ty = int(step["tx"]), int(step["ty"])
        drag_ms = int(step.get("drag_ms", 600))
        direction = step.get("dir", "none")
        sx, sy = int(step.get("swipe_x", tx)), int(step.get("swipe_y", ty))
        expect_drop = step.get("expect_deploy_drop", True)
        expect_cost_drop = bool(step.get("expect_cost_drop", False))
        select_first = bool(step.get("select_first", False))

        def stone_cooling():
            roi = self.frame()[790:865, cx-45:cx+45].astype("int16")
            red = (roi[:, :, 0] > roi[:, :, 1] + 35) & (roi[:, :, 0] > roi[:, :, 2] + 35)
            return red.mean() > 0.35

        if step.get("expect_stone_cooldown") and stone_cooling():
            return before, False

        for attempt in range(2):
            if select_first:
                self.tap(cx, 820)
                time.sleep(0.25)
            self.drag(cx, 820, tx, ty, ms=drag_ms)
            time.sleep(0.35)
            if direction != "none":
                dx, dy = {
                    "left": (-230, 0),
                    "right": (230, 0),
                    "up": (0, -230),
                    "down": (0, 230),
                }[direction]
                self.drag(sx, sy, sx + dx, sy + dy, ms=250)
                time.sleep(0.35)
            after = self.state()
            if step.get("expect_hand_drop"):
                # Single-use terrain cards cost zero even when in debt.
                # Repeating the gesture could deploy the neighbouring card.
                n = len(before.get("cards", []))
                if not n or len(after.get("cards", [])) != n - 1 or not after.get("cards"):
                    return after, False
            if step.get("expect_stone_cooldown"):
                # Debt and the contract surcharge make the DP change ambiguous.
                # A used stone has a red overlay for 4 s. Never retry blindly.
                if not stone_cooling():
                    return after, False
            ok = True
            if expect_drop:
                b_dl, a_dl = before.get("deploy_left"), after.get("deploy_left")
                if not (isinstance(b_dl, int) and isinstance(a_dl, int) and a_dl < b_dl):
                    ok = False
            if expect_cost_drop:
                b_c, a_c = before.get("cost"), after.get("cost")
                if not (isinstance(b_c, int) and isinstance(a_c, int) and a_c < b_c):
                    ok = False
            if ok:
                return after, True
            if attempt == 0:
                print(
                    f"  [retry deploy] {step.get('id')} deploy_left {before.get('deploy_left')}->{after.get('deploy_left')} "
                    f"cost {before.get('cost')}->{after.get('cost')}",
                    flush=True,
                )
                self.tap(*CLOSE_PANEL_XY)
                time.sleep(0.25)
        return self.state(), False

    def do_skill(self, step: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        x, y = int(step["x"]), int(step["y"])
        sx, sy = int(step.get("skill_x", SKILL_XY[0])), int(step.get("skill_y", SKILL_XY[1]))
        wait_budget_ms = int(step.get("wait_ready_ms", 2000))
        if wait_budget_ms > 0 and not step.get("legacy_ready_wait"):
            # Keep the unit selected (the game runs at 0.2x while its panel is open) and press the skill
            # the moment the panel shows READY. Before, an unready skill was retried every 600 ms by
            # closing the panel, running, and selecting again.
            wait_step = {"x": x, "y": y, "stable_frames": 1,
                         "timeout": wait_budget_ms / 1000 / SPEED_MULT["slow"] + 3}
            st, err = self.wait_condition(wait_step, {"skill_ready": True}, selected=True)
            ready_wait = dict(self.wait_log)
            if err is None:
                self.tap(sx, sy)
                time.sleep(0.3)
                after = self.state()
                self.wait_log = ready_wait
                if after.get("speed") == "1x":
                    return after, True
            print(f"  [wait skill] {step.get('id')} not pressed while selected ({err}); falling back", flush=True)
            if st.get("scene") == "battle_paused":
                self.tap(*CLOSE_PANEL_XY)
                time.sleep(0.25)
            wait_budget_ms = 0   # the fallback below still tries once
        waited_ms = 0
        max_attempts = max(10, wait_budget_ms // 600 + 3)
        for attempt in range(max_attempts):
            st = self.select_unit(x, y)
            if st.get("speed") != "1x":
                self.tap(sx, sy)
                time.sleep(0.3)
                after = self.state()
                if after.get("speed") == "1x":
                    return after, True
                self.tap(*CLOSE_PANEL_XY)
                time.sleep(0.2)
                if waited_ms >= wait_budget_ms:
                    return self.state(), False
                print(f"  [wait skill] {step.get('id')} not ready yet, running 600ms", flush=True)
                self.run_ms(600)
                waited_ms += 600
            else:
                if attempt >= 1:
                    return st, False
                print(f"  [retry sel] {step.get('id')} unit not selected at ({x},{y})", flush=True)
        return self.state(), False

    def do_retreat(self, step: dict[str, Any]) -> dict[str, Any]:
        before = self.state()
        x, y = int(step["x"]), int(step["y"])
        rx, ry = int(step.get("retreat_x", RETREAT_XY[0])), int(step.get("retreat_y", RETREAT_XY[1]))
        if "selected_ms" in step:
            ms = int(step["selected_ms"])
            if ms <= 0:
                raise ValueError("selected_ms must be positive")
            self.wait_log = {"selected_ms": 0, "retreat_confirmed": False}
            st = self.select_unit(x, y)
            if st.get("scene") != "battle_paused" or not self.panel_visible(self.frame()):
                return st
            st = self.run_ms(ms, SPEED_MULT["slow"])
            self.wait_log["selected_ms"] = ms
            # Never retry a timed withdrawal on a potentially empty tile.
            if st.get("scene") != "battle_paused" or not self.panel_visible(self.frame()):
                return st
            self.shot("selected_" + step["id"])
            self.tap(rx, ry)
            time.sleep(.35)
            after = self.state()
            slots = before.get("deploy_left")
            self.wait_log["retreat_confirmed"] = (
                isinstance(slots, int) and after.get("deploy_left") == slots + 1
                and after.get("scene") == "battle_paused")
            return after
        for attempt in range(2):
            st = self.select_unit(x, y)
            if st.get("speed") != "1x":
                self.tap(rx, ry)
                time.sleep(0.35)
                after = self.state()
                b_dl, a_dl = before.get("deploy_left"), after.get("deploy_left")
                if isinstance(b_dl, int) and isinstance(a_dl, int) and a_dl > b_dl:
                    return after
            if attempt == 0:
                print(f"  [retry retreat] {step.get('id')}", flush=True)
                self.tap(*CLOSE_PANEL_XY)
                time.sleep(0.2)
        return self.state()

    def check_assertions(self, step: dict[str, Any], st: dict[str, Any]) -> tuple[list[str], str | None]:
        warns: list[str] = []
        if st.get("life") == 0 or st.get("scene") == "other":
            return warns, f"battle failed or exited (scene={st.get('scene')}, life={st.get('life')})"
        exp = step.get("expect") or {}
        if "card_count" in exp:
            count = len(st.get("cards") or [])
            if count != exp["card_count"]:
                return warns, f"card_count expected {exp['card_count']}, got {count}; check squad and support"
        if "deploy_left" in exp and st.get("deploy_left") != exp["deploy_left"]:
            # unlucky_deploy: someone died before this point (Runs 47/48: Tragodia or Silver Ash before
            # Kal'tsit's S3); the plan cannot go on, so let autoloop retry instead of stopping for a person.
            tag = "unlucky: " if exp.get("unlucky_deploy") else ""
            return warns, f"{tag}deploy_left expected {exp['deploy_left']}, got {st.get('deploy_left')}"
        if "abort_below_enemies" in exp:
            # A known bad branch (enemies slipping out of Mantra's S3 at 438 s go home; waiting does not
            # help): stop early so the caller can retry the battle instead of playing a lost run out.
            en = st.get("enemies")
            if isinstance(en, list) and len(en) == 2 and en[0] < exp["abort_below_enemies"]:
                return warns, f"unlucky: enemies {en[0]} < {exp['abort_below_enemies']}"
        if "min_enemies" in exp:
            en = st.get("enemies")
            if not (isinstance(en, list) and len(en) == 2 and en[0] >= exp["min_enemies"]):
                warns.append(f"enemies expected >={exp['min_enemies']}, got {en}")
        if "max_enemies" in exp:
            en = st.get("enemies")
            if not (isinstance(en, list) and len(en) == 2 and en[0] <= exp["max_enemies"]):
                warns.append(f"enemies expected <={exp['max_enemies']}, got {en}")
        if "min_cost" in exp:
            c = st.get("cost")
            if not (isinstance(c, int) and c >= exp["min_cost"]):
                warns.append(f"cost expected >={exp['min_cost']}, got {c}")
        return warns, None

    def execute_step(self, step: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
        op = step["op"]
        skill_ok = True
        deploy_ok = True
        self.wait_log = {}
        wait_error = None
        if "when" in step:
            if op not in ("skill", "retreat"):
                raise ValueError("when requires skill or retreat")
            st, wait_error = self.wait_condition(step, step["when"], selected=True)
            if wait_error is None:
                prefix, coords = ("skill", SKILL_XY) if op == "skill" else ("retreat", RETREAT_XY)
                self.tap(int(step.get(prefix+"_x", coords[0])), int(step.get(prefix+"_y", coords[1])))
                time.sleep(.35)
                frame = self.frame()
                after = self.state(frame)
                if after.get("scene") != "battle_paused" or self.panel_visible(frame):
                    wait_error = f"{op} not confirmed"
                elif op == "retreat" and (not isinstance(after.get("deploy_left"), int)
                        or not isinstance(st.get("deploy_left"), int)
                        or after["deploy_left"] != st["deploy_left"] + 1):
                    wait_error = "retreat did not free a slot"
                st = after
        elif op == "run":
            ms = int(step["ms"])
            speed = float(step.get("speed_mult", 1.0))
            if "sync" in step:
                from gauge import read_fill
                sync = step["sync"]
                frame = self.frame()
                st = self.state(frame)
                at = read_fill(frame, sync["cycle"])
                low, high = sync["range"]
                if (st.get("scene") != "battle_paused" or st.get("speed") != "1x"
                        or not low <= at <= high or at >= sync["target"]):
                    wait_error = f"unconfirmed gauge anchor ({at:.2f} s)"
                else:
                    self.game_t = at
                    ms = round((sync["target"]-at)*1000/speed)
                    self.wait_log = {"gauge_s": round(at, 3), "adjusted_ms": ms}
            if not wait_error:
                st = self.run_ms(ms, speed)
                if st.get("scene") == "battle_running":
                    self.tap(*PAUSE_XY)
                    time.sleep(.35)
                    st = self.state()
                    wait_error = "pause delayed, replay timing no longer reliable"
        elif op == "until":
            condition = {k: step[k] for k in ("cost", "enemies", "deploy_left", "timer", "bar") if k in step}
            st, wait_error = self.wait_condition(step, condition)
            if wait_error == "condition timeout" and step.get("on_timeout") == "warn":
                # Go on anyway (e.g. retreat even if the enemy was not killed), but say so.
                wait_error = None
                self.wait_log["timed_out"] = True
        elif op in ("deploy", "device"):
            if op == "device" and "expect_deploy_drop" not in step:
                step = {**step, "expect_deploy_drop": False}
            st, deploy_ok = self.do_deploy(step)
        elif op == "skill":
            st, skill_ok = self.do_skill(step)
        elif op == "retreat":
            st = self.do_retreat(step)
            if self.wait_log.get("retreat_confirmed") is False:
                wait_error = "timed retreat unconfirmed"
        elif op == "withdraw_token":
            # A free summon does not change the operator slot count. Do not retry
            # on an empty tile: it can select another unit as the camera shifts.
            before = self.state()
            st = self.select_unit(int(step["x"]), int(step["y"]))
            if st.get("scene") != "battle_paused" or not self.panel_visible(self.frame()):
                wait_error = "summon panel not open"
            else:
                self.shot("selected_" + step["id"])
                self.tap(*RETREAT_XY)
                time.sleep(.35)
                frame = self.frame()
                st = self.state(frame)
                if (st.get("scene") != "battle_paused" or self.panel_visible(frame)
                        or st.get("deploy_left") != before.get("deploy_left")):
                    wait_error = "summon dismissal unconfirmed"
        elif op == "tap":
            self.tap(int(step["x"]), int(step["y"]))
            time.sleep(0.3)
            st = self.state()
        elif op == "shot":
            st = self.shot(step.get("name", step["id"]))
        else:
            raise ValueError(f"Unknown op: {op}")

        if step.get("shot"):
            self.shot(str(step["shot"]))
        warns, err = self.check_assertions(step, st)
        late = self.wait_log.get("late_s")
        if isinstance(late, float) and late > float(step.get("late_warn_s", 0.3)):
            warns.append(f"already {late:.1f} s past the timer target")
        if self.wait_log.get("timed_out"):
            warns.append(f"wait timed out, went on: {self.wait_log.get('observed')}")
        err = wait_error or err
        if not deploy_ok and err is None:
            err = f"deploy/device did not take effect (cost={st.get('cost')}, deploy_left={st.get('deploy_left')})"
        if not skill_ok and err is None:
            err = f"skill failed to activate at ({step.get('x')},{step.get('y')})"
        if self.clock is not None:
            frame = self.frame()
            clock = self.read_clock(self.state(frame), frame, self.clock)
        clean = {k: v for k, v in st.items() if k != "cards"}
        if self.clock is not None:
            clean["clock"] = clock
        clean.update(self.wait_log)
        clean["id"] = step["id"]
        clean["op"] = op
        clean["game_t"] = round(self.game_t, 2)
        if step.get("shot"):
            clean["checkpoint"] = str(step["shot"])
        if warns:
            shot_name = f"warn_{step['id']}"
            self.shot(shot_name)
            clean["warns"] = warns
            self.alerts.append({
                "level": "warn",
                "id": step["id"],
                "game_t": clean["game_t"],
                "reasons": warns,
                "state": {k: clean.get(k) for k in ("cost", "enemies", "life", "deploy_left", "scene")},
                "shot": str(self.out_dir / f"{shot_name}.jpg"),
            })
        if err:
            shot_name = f"fail_{step['id']}"
            self.shot(shot_name)
            clean["error"] = err
            self.alerts.append({
                "level": "fatal",
                "id": step["id"],
                "game_t": clean["game_t"],
                "reasons": [err],
                "state": {k: clean.get(k) for k in ("cost", "enemies", "life", "deploy_left", "scene")},
                "shot": str(self.out_dir / f"{shot_name}.jpg"),
            })
        self.log_rows.append(clean)
        return clean, err


def archive_seven(plan, args, rows):
    """Keep separate attempts. Finishing a partial plan never means victory."""
    if plan.get("name") not in {"870-jp-seven-opening", "870-jp-five-ice"} or not rows:
        return
    payload = json.dumps(plan, sort_keys=True, ensure_ascii=False).encode()
    folder = args.out / "attempts" / hashlib.sha256(payload).hexdigest()[:16]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "plan.json").write_bytes(payload)
    entry = dict(mode="start" if args.start else "retry" if args.retry else "resume",
                 from_id=args.from_id, to_id=args.to_id, rows=rows)
    stamp = time.time_ns()
    # Keep the pre-stamp, post-stamp and exit crops together for each attempt.
    panels = []
    for row in rows:
        key = row.get("checkpoint", "")
        if not key.startswith("trace_") or not key.isidentifier():
            continue
        path = args.out / f"{key}.jpg"
        frame = cv2.imread(str(path)) if path.exists() else None
        if frame is None or frame.shape[:2] != (450, 800):
            continue
        crop = frame[:285, 245:580].copy()
        cv2.putText(crop, f"{row['game_t']:.2f}s {key[6:]}", (6, 277),
                    cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 255, 255), 1)
        panels.append(crop)
    if panels:
        entry["trace"] = f"{stamp}.jpg"
        cv2.imwrite(str(folder / entry["trace"]), cv2.hconcat(panels))
    (folder / f"{stamp}.json").write_text(
        json.dumps(entry, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan", type=Path)
    ap.add_argument("--start", action="store_true", help="Click Operation Start and pause at t=0")
    ap.add_argument("--retry", action="store_true", help="In-battle retry and pause at t=0")
    ap.add_argument("--from", dest="from_id", default=None, help="Start from step id (inclusive)")
    ap.add_argument("--to", dest="to_id", default=None, help="Stop after step id (inclusive)")
    ap.add_argument("--out", type=Path, default=ROOT / "tmp/cc/play")
    args = ap.parse_args()

    plan = load_plan(args.plan)
    steps: list[dict[str, Any]] = plan["steps"]
    runner = Runner(ROOT / "knowledge/profiles/mumu-cn.json", args.out)
    clock = plan.get("clock")
    if clock:
        runner.clock = {k: clock[k] for k in ("card", "card_x") if k in clock} or {"card": 0}
        runner.clock_offset = float(clock.get("offset", 0.0))
    try:
        if args.start:
            st = runner.start_battle("start")
            print("START:", json.dumps({k: v for k, v in st.items() if k != "cards"}, ensure_ascii=False), flush=True)
        elif args.retry:
            st = runner.start_battle("retry")
            print("RETRY:", json.dumps({k: v for k, v in st.items() if k != "cards"}, ensure_ascii=False), flush=True)

        active = args.from_id is None
        for step in steps:
            sid = str(step["id"])
            if not active:
                if sid == args.from_id:
                    active = True
                else:
                    continue
            res, err = runner.execute_step(step)
            print(json.dumps(res, ensure_ascii=False), flush=True)
            if err:
                print(f"HALT at {sid}: {err}", file=sys.stderr, flush=True)
                (args.out / "last_run.json").write_text(
                    json.dumps(runner.log_rows, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                (args.out / "alerts.json").write_text(
                    json.dumps(runner.alerts, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                return 2
            if args.to_id is not None and sid == args.to_id:
                break

        (args.out / "last_run.json").write_text(
            json.dumps(runner.log_rows, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (args.out / "alerts.json").write_text(
            json.dumps(runner.alerts, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return 0
    finally:
        runner.close()
        archive_seven(plan, args, runner.log_rows)


if __name__ == "__main__":
    raise SystemExit(main())

