"""Deterministic game-time replay runner for CC Bokusen-shokaku (MuMu 1600x900).

Usage:
  python experiments/2026-12-11_cc-bokusen-shokaku/play.py plan.json [--profile PATH] [--start|--retry] [--from ID] [--to ID]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = ROOT / "knowledge/profiles/mumu-cn.json"
sys.path.insert(0, str(ROOT / "scripts"))

import cv2
import numpy as np
from ak_backend import open_backend
import state_detect
import card_timer
import gauge

PAUSE_XY = (1512, 58)
SPEED_XY = (1372, 62)   # 1x/2x toggle, left of the pause button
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


def ready_stone_x(frame):
    """White stone face in late hands of four to seven cards."""
    if frame.shape[:2] != (900, 1600):
        return None
    matches = []
    for x in (1085, 929, 780, 634):
        # The debt icon can obscure the top half of the white disc.
        patch = frame[824:840, x-14:x+14, :3]
        if (patch.min(axis=2) > 195).mean() > .60:
            matches.append(x)
    if len(matches) == 1:
        return matches[0]
    # Fuller hands (route 2 late game, 10-12 cards): right-aligned slots ~149 px apart.
    scores = []
    for k in range(12):
        x = round(1546 - k*149)
        if x < 20:
            break
        patch = frame[824:840, x-14:x+14, :3]
        scores.append(((patch.min(axis=2) > 195).mean(), x))
    scores.sort(reverse=True)
    if scores and scores[0][0] > .6 and (len(scores) < 2 or scores[1][0] < .45):
        return scores[0][1]
    return None


def upper_wall_state(frame):
    """Paused, unselected RGB board at 106.38 s only. The mountain has a flat pale top."""
    if frame.shape[:2] == (900, 1600):
        frame = cv2.resize(frame, (800, 450), interpolation=cv2.INTER_AREA)
    if frame.shape[:2] != (450, 800):
        return "unknown"
    patch = frame[76:101, 455:485, :3]
    mean = patch.mean(axis=(0, 1))
    spread = patch.std(axis=(0, 1))
    if max(abs(mean - [106, 101, 97])) < 12 and spread.max() < 10:
        return "wall"
    if mean.max() < 64 and spread.min() > 15:
        return "open"
    return "unknown"


def card_cooling(frame, cx):
    """A card on cooldown (stone recharge, redeploy) is tinted red."""
    roi = frame[790:865, cx-45:cx+45].astype("int16")
    red = (roi[:, :, 0] > roi[:, :, 1] + 35) & (roi[:, :, 0] > roi[:, :, 2] + 35)
    return red.mean() > 0.35


PORTRAIT_DIR = ROOT / "tmp" / "cc" / "hand_own"
PORTRAIT_MIN = 0.8   # own2108: Mantra card under a red badge scored 0.538 on the wrong card; below this keep the plan x
_portraits: dict[str, Any] = {}


def find_portrait(frame, name):
    """x of the hand card whose portrait matches tmp/cc/hand_own/<name>.png (RGB frame).

    The hand is sorted by the current cost, which changes with the squad and Silver Ash's swap,
    so a fixed card_x picks the wrong card once the squad changes (own Closure, 2026-12-19).
    The template is a badge-free strip (y 818-866) of the card face. Returns (x, score) or (None, score)."""
    if name not in _portraits:
        # <name>.png plus any <name>_*.png: a unit's card art changes with the portrait setting
        # (user 2026-12-20: the support Mantra showed another art today, old template scored 0.54).
        paths = [PORTRAIT_DIR / f"{name}.png", *sorted(PORTRAIT_DIR.glob(f"{name}_*.png"))]
        _portraits[name] = [t for t in (cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_GRAYSCALE)
                                      for p in paths if p.is_file() and p.stat().st_size)
                            if t is not None]
    tpls = _portraits[name]
    if not tpls:
        return None, 0.0
    if frame.shape[:2] != (900, 1600):
        frame = cv2.resize(frame, (1600, 900), interpolation=cv2.INTER_AREA)
    band = cv2.cvtColor(np.ascontiguousarray(frame[805:880, :, :3]), cv2.COLOR_RGB2GRAY)
    best, x = -1.0, None
    for tpl in tpls:
        res = cv2.matchTemplate(band, tpl, cv2.TM_CCOEFF_NORMED)
        _, score, _, loc = cv2.minMaxLoc(res)
        if score > best:
            best, x = score, int(loc[0] + tpl.shape[1] // 2)
    return (x if best >= PORTRAIT_MIN else None), round(float(best), 3)


def mountain_32_state(frame):
    """Paused, unselected RGB board right after the 60 s stamp (route 2). The 山字 at (3,2) has a pale top.
    Paused (dimmed) board, 21 runs: present R 105-106 (std 3), absent R 31 (std 14); every run without it lost
    at 72-84 s. Running frames are brighter (present ~190, absent 64-84), so only pass a paused frame."""
    if frame.shape[:2] == (900, 1600):
        frame = cv2.resize(frame, (800, 450), interpolation=cv2.INTER_AREA)
    if frame.shape[:2] != (450, 800):
        return "unknown"
    red = frame[160:176, 302:338, 0].mean()
    if red > 80:
        return "wall"
    if red < 55:
        return "open"
    return "unknown"


# Mean luma of 4x4 blocks in the selected Bagpipe view, A79 at 248.541s.
# Only valid for this deployment and the 1600x900 Japanese emulator layout.
_COIN_BLOCKS = np.array([
    [62,75,80,85,95,95,100,110,151,155],
    [84,83,100,101,96,118,95,137,203,197],
    [92,100,108,106,153,145,139,134,170,183],
    [91,97,115,202,194,146,142,135,126,149],
    [90,90,123,167,194,191,140,136,119,113],
    [109,92,128,140,135,130,133,150,110,105],
    [106,111,144,142,151,134,124,114,116,96],
    [94,95,105,100,109,108,107,109,102,87],
    [82,84,80,82,97,103,103,89,83,77],
    [76,66,82,82,78,82,82,80,78,76],
], dtype=np.uint8)


def bagpipe_coin_score(frame):
    if frame.shape[:2] != (900, 1600):
        return 0.0
    patch = cv2.cvtColor(frame[300:348,928:976], cv2.COLOR_RGB2GRAY)
    small = cv2.resize(patch, (12,12), interpolation=cv2.INTER_AREA)
    return float(cv2.matchTemplate(small, _COIN_BLOCKS, cv2.TM_CCOEFF_NORMED).max())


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
        self.cfg = json.loads(profile_path.read_text(encoding="utf-8-sig"))
        self.be = open_backend(self.cfg)
        self.W, self.H = self.be.get_size()
        # Both the plan and the hardcoded button/recognition boxes use native pixels.
        if (self.W, self.H) != (1600, 900):
            self.be.close()
            raise ValueError(f"CC replay requires a 1600x900 display, got {self.W}x{self.H}")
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

    def drag(self, x0: float, y0: float, x1: float, y1: float, ms: int = 600,
             *, start_ms: int = 150, end_ms: int = 300) -> None:
        self.be.drag_rel(
            *self.rel(x0, y0), *self.rel(x1, y1),
            duration_ms=ms, force=True, start_hold_ms=start_ms, end_hold_ms=end_ms,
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
            # own429/own804: the settings menu sometimes opened too slowly, the retry tap missed and
            # the old battle carried on. Check that a fresh battle started; else try again, slower.
            for wait in (0.6, 1.2, 2.0):
                self.tap(*CLOSE_PANEL_XY)
                time.sleep(0.25)
                self.tap(95, 65)
                time.sleep(wait)
                self.tap(800, 420)
                self.game_t = 0.0
                st = self.ensure_paused()
                if st.get("scene") not in ("battle_running", "battle_paused"):
                    # The daily reset may have sent us to the title screen.
                    # Let s00 capture that screen instead of opening settings.
                    return st
                en = st.get("enemies")
                if st.get("deploy_left") == 5 or (isinstance(en, list) and en and en[0] == 0):
                    return st
                print(f"  [retry] old battle still showing ({st.get('deploy_left')}, {en}); retrying", flush=True)
            return st
        elif mode == "loaded":
            # The previous run already pressed retry when it stopped (--pre-retry), so the new battle
            # is loading. Wait for it; if the old battle is still there, do the normal retry.
            self.game_t = 0.0
            st = self.ensure_paused()
            if st.get("scene") not in ("battle_running", "battle_paused"):
                return st
            en = st.get("enemies")
            if st.get("deploy_left") == 5 or (isinstance(en, list) and en and en[0] == 0):
                return st
            print(f"  [loaded] old battle still showing ({st.get('deploy_left')}, {en}); retrying", flush=True)
            return self.start_battle("retry")
        self.game_t = 0.0
        return self.ensure_paused()

    def press_retry(self) -> None:
        """Open the settings menu and press retry, without waiting for the new battle."""
        self.tap(*CLOSE_PANEL_XY)
        time.sleep(0.25)
        # own2405: pressed with a unit panel still open (Ascalon selected after her S2 failed) and the
        # battle ended in MISSION FAILED instead of a retry. Make sure the panel is gone first.
        for _ in range(3):
            if not self.panel_visible(self.frame()):
                break
            self.tap(*CLOSE_PANEL_XY)
            time.sleep(0.35)
        self.tap(95, 65)
        time.sleep(0.8)
        self.tap(800, 420)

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
        if "stone_ready" in condition:
            st["stone_ready"] = not card_cooling(frame, int(condition["stone_ready"]["card_x"]))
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
            if key == "stone_ready":
                if st.get("stone_ready") is not True:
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
        if condition and "enemies_gain" in condition:
            # Kills counted from now (user 2026-12-19: the 238 s 飛賊 is counted, but the total at that
            # moment varies with the other kills, so wait for "one more than now" instead of a number).
            en0 = self.state().get("enemies")
            if not (isinstance(en0, list) and len(en0) == 2 and isinstance(en0[0], int)):
                return {"enemies": en0}, "kill count unreadable for enemies_gain"
            gain = int(condition["enemies_gain"])
            condition = {k: v for k, v in condition.items() if k != "enemies_gain"}
            condition["enemies"] = en0[0] + gain
        if not condition or not condition.keys() <= {"cost", "enemies", "deploy_left", "timer", "bar", "skill_ready", "stone_ready"}:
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
        # Long waits (user 2026-12-19): run at 2x until the bar reaches fast_until_bar, then back to
        # 1x for the last stretch, so the stop lands with the usual precision.
        fast_until = step.get("fast_until_bar")
        fast_on = False
        fast_start = fast_elapsed = 0.0
        cut = step.get("early_dp_cut")
        early_count = 0
        # own58013: the first unpause after Kal'tsit was dropped. Only opt-in
        # DP waits can repeat, and only if every sample stayed at rest.
        initial_dp = st.get("cost")
        held_pause = (step.get("retry_held_pause", False) and not selected
                      and fast_until is None and set(condition) == {"cost"}
                      and isinstance(initial_dp, int) and st.get("life") == 1)
        held_samples = 0
        while time.monotonic()-start < timeout:
            elapsed = time.monotonic()-start
            if st.get("scene") not in ("battle_running", "battle_paused") or st.get("life") == 0:
                reason = "battle exited during wait"
                break
            if selected and not self.panel_visible(frame):
                reason = "lost selected unit"
                break
            if cut and running:
                b, dp = st.get("bar"), st.get("cost")
                low = (isinstance(b, float) and cut["from"] <= b <= cut["to"]
                       and isinstance(dp, int) and 0 <= dp < cut["min_cost"])
                early_count = early_count + 1 if low else 0
                if early_count >= 2:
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
                    if (fast_until is not None and not selected and isinstance(st.get("bar"), float)
                            and st["bar"] < float(fast_until) - 0.5):
                        self.tap(*SPEED_XY)
                        fast_on = True
                        fast_start = time.monotonic()
            time.sleep(.035 if selected else .08)
            frame = self.frame()
            prev_timer = st.get("timer")
            st = self.add_timer(self.read_battle_state(frame, with_cards="timer" in condition),
                                frame, condition)
            if held_pause:
                held_pause = (st.get("scene") == "battle_paused" and st.get("life") == 1
                              and st.get("cost") == initial_dp)
                held_samples += 1
            if fast_on and isinstance(st.get("bar"), float) and st["bar"] >= float(fast_until):
                self.tap(*SPEED_XY)
                fast_on = False
                fast_elapsed += time.monotonic() - fast_start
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
        if (held_pause and running and reason == "condition timeout" and held_samples >= 3
                and elapsed >= .5 and not self.matches(st, condition)):
            # Re-enter through the normal fresh paused-battle check. No game
            # time elapsed in this wait, and a second dropped tap must stop.
            st, reason = self.wait_condition({**step, "retry_held_pause": False}, condition)
            self.wait_log["held_pause_retry"] = True
            return st, reason
        if fast_on:
            fast_elapsed += time.monotonic() - fast_start
        if running:
            if st.get("scene") == "battle_running":
                self.tap(*PAUSE_XY)
                time.sleep(.3)
            if fast_on:
                # Back to 1x before the next action (the toggle also works while paused).
                self.tap(*SPEED_XY)
                time.sleep(.2)
                fast_on = False
            if fast_until is not None:
                self.game_t += fast_elapsed * 2 + max(0.0, elapsed - fast_elapsed)
            else:
                self.game_t += elapsed * (.2 if selected else 2 if st.get("speed") == "2x" else 1)
        frame = self.frame()
        st = self.add_timer(self.state(frame), frame, condition)
        # own49021: the tap at 136.25 s was lost. While the unit is selected
        # time still runs at 0.2x. Check a second frame before trying once
        # more, and never toggle the pause button on a stale result screen.
        recovered = False
        if (selected and running and reason is None and st.get("scene") == "battle_running"
                and self.panel_visible(frame)):
            frame = self.frame()
            st = self.add_timer(self.state(frame), frame, condition)
            if (st.get("scene") == "battle_running" and st.get("life") == 1
                    and self.panel_visible(frame) and self.matches(st, condition)):
                self.tap(*PAUSE_XY)
                extra = time.monotonic() - start - elapsed
                self.game_t += extra * SPEED_MULT["slow"]
                elapsed += extra
                time.sleep(.3)
                frame = self.frame()
                st = self.add_timer(self.state(frame), frame, condition)
                recovered = st.get("scene") == "battle_paused"
        self.wait_log = {"waited": round(elapsed, 3), "condition": condition,
                         "observed": {k: st.get(k) for k in condition}}
        if recovered:
            self.wait_log["selected_pause_recovered"] = True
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
        elif early_count >= 2:
            # Two matching frames, then confirm at rest after restoring 1x.
            # A late DP tick or an uncertain read falls back to the regular cut.
            b, dp = st.get("bar"), st.get("cost")
            if (isinstance(b, float) and cut["from"] <= b <= cut["to"] + .3
                    and isinstance(dp, int) and 0 <= dp < cut["min_cost"]):
                self.wait_log["early_dp"] = {"bar": b, "cost": dp}
                reason = f"unlucky: {step['id']} early DP {dp} < {cut['min_cost']}"
            else:
                return self.wait_condition({**step, "early_dp_cut": None}, condition, selected)
        elif not self.matches(st, condition):
            # The paused frame can read the bar a little behind the running reading that met the target
            # (v2y01: 172.61 for ge 172.75). Within 0.3 s that is reading jitter, not a missed target.
            relaxed = dict(condition)
            if running and isinstance(condition.get("bar"), dict) and isinstance(st.get("bar"), float):
                relaxed["bar"] = {**condition["bar"], "ge": float(condition["bar"]["ge"]) - 0.3}
            pb = st.get("bar")
            bc = condition.get("bar") if isinstance(condition.get("bar"), dict) else None
            if relaxed != condition and self.matches(st, relaxed):
                self.wait_log["bar_jitter"] = True
            elif (running and bc and (pb is None or (isinstance(pb, float)
                    and pb > float(bc["ge"]) + float(bc.get("window", 6))))
                    and self.matches(st, {k: v for k, v in condition.items() if k != "bar"})):
                # own29025: the stop met ge 223.79 while running, then the paused frame read the
                # nearly empty bar as 255.96. A paused reading far past the window is a misread; so is no
                # reading at all (own29025d u08: Ascalon selected at 264.3, paused bar unreadable).
                self.wait_log["bar_misread"] = pb
            elif (running and bc and isinstance(pb, float) and pb < float(bc["ge"])
                    and step.get("_early_retries", 0) < 2):
                # own38039: the running read met ge 259.85 but the paused frame read 259.32: the running
                # reading was ahead. Still before the target, so wait again instead of halting.
                print(f"  [re-wait] {step.get('id')}: paused bar {pb} < {bc['ge']}, waiting again", flush=True)
                step["_early_retries"] = step.get("_early_retries", 0) + 1
                try:
                    return self.wait_condition(step, condition, selected)
                finally:
                    step.pop("_early_retries", None)
            else:
                reason = reason or "condition changed during pause"
        return st, reason

    def select_unit(self, x: int, y: int) -> dict[str, Any]:
        # A tap on a unit while paused does not open its panel (tested 2026-12-20 on Closure, three
        # spots), so unpause for a moment. No gap between unpause and the unit tap: that still selects
        # (also a unit still dropping in right after its deploy) and keeps the 1x stretch to ~0.02 s.
        # own27014: a unit panel was still open here, so the unit tap landed on that panel's retreat
        # button (RETREAT_XY 755,285 sits right by a centred unit) and Closure was retreated instead of
        # selected. Close any open panel before tapping the unit.
        for _ in range(3):
            if not self.panel_visible(self.frame()):
                break
            self.tap(*CLOSE_PANEL_XY)
            time.sleep(0.3)
        self.tap(*PAUSE_XY)
        self.tap(x, y)
        time.sleep(0.08)
        self.tap(*PAUSE_XY)
        time.sleep(0.3)
        self.game_t += 0.05
        return self.state()

    def do_deploy(self, step: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        before = self.state()
        cx = int(step["card_x"])
        if step.get("find_ready_stone"):
            cx = ready_stone_x(self.frame())
            if cx is None:
                return before, False
        elif "card" in step and isinstance(step["card"], str):
            found, score = find_portrait(self.frame(), step["card"])
            print(f"  [card] {step.get('id')} {step['card']} -> {found} (score {score}, plan x {cx})", flush=True)
            if found is not None:
                cx = found
        elif "card_cost" in step:
            # Find the card by its cost label: a fixed x picks the wrong card when the hand changes
            # (Run 40 deployed another card in Bagpipe's place after Silver Ash's card came back).
            found = card_timer.find_card(self.frame(), str(step["card_cost"]))
            if found is not None:
                cx = found
        tx, ty = int(step["tx"]), int(step["ty"])
        drag_ms = int(step.get("drag_ms", 450))   # 600 -> 450 (user 2026-12-19: faster ops; drags run while paused)
        if cx < 100:
            # The leftmost card (Ines at x=50) missed the faster drag twice (own1410 once, own1415 both
            # tries): start a little inside the edge and drag at the old speed.
            cx = max(cx, 70)
            drag_ms = max(drag_ms, 600)
        direction = step.get("dir", "none")
        sx, sy = int(step.get("swipe_x", tx)), int(step.get("swipe_y", ty))
        expect_drop = step.get("expect_deploy_drop", True)
        expect_cost_drop = bool(step.get("expect_cost_drop", False))
        select_first = bool(step.get("select_first", False))

        def stone_cooling():
            return card_cooling(self.frame(), cx)

        if step.get("expect_stone_cooldown") and stone_cooling():
            return before, False

        for attempt in range(2):
            # Only shorten the paused opening gestures on the first attempt.
            # Keep the long card drag at the left edge and the full retry path.
            quick = (not attempt and step.get("quick_paused") and
                     before.get("scene") == "battle_paused" and direction != "none")
            if select_first:
                self.tap(cx, 820)
                # own34017c: the (3,0) stone at 238.5 missed twice; the tilted view may still be moving
                # 0.25 s after the card tap. Steps can ask for a longer settle.
                time.sleep(int(step.get("select_wait_ms", 250)) / 1000)
            if quick and cx >= 100:
                # The short gesture only applies to an explicitly opted-in first
                # attempt. Preserve the configured full drag for the retry.
                first_ms = int(step.get("quick_drag_ms", drag_ms))
                self.drag(cx, 820, tx, ty, ms=first_ms, start_ms=105, end_ms=140)
            else:
                self.drag(cx, 820, tx, ty, ms=drag_ms)
            time.sleep(0.19 if quick else 0.28)
            if direction != "none":
                dx, dy = {
                    "left": (-230, 0),
                    "right": (230, 0),
                    "up": (0, -230),
                    "down": (0, 230),
                }[direction]
                if quick:
                    self.drag(sx, sy, sx + dx, sy + dy, ms=160, start_ms=75, end_ms=90)
                else:
                    self.drag(sx, sy, sx + dx, sy + dy, ms=250)
                time.sleep(0.22 if quick else 0.28)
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
                    # The card is still ready, so nothing was placed (v2v01 36.6 s, v2x03 29.8 s: the
                    # drag was dropped). One more drag is safe once no unit panel is open.
                    if attempt == 0 and after.get("scene") == "battle_paused" and not self.panel_visible(self.frame()):
                        print(f"  [retry stone] {step.get('id')} card still ready after the drag", flush=True)
                        time.sleep(0.2)
                        continue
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

    def wait_bagpipe_coin(self, limit_ms):
        """Pause on a flying coin or at the original timed withdrawal deadline."""
        self.tap(*PAUSE_XY)
        start = time.perf_counter()
        best = 0.0
        try:
            while (time.perf_counter()-start)*1000 < limit_ms:
                best = max(best, bagpipe_coin_score(self.frame()))
                if best >= 0.86:
                    break
                time.sleep(.006)
        finally:
            elapsed = time.perf_counter()-start
            self.tap(*PAUSE_XY)
        self.wait_log.update(coin_score=round(best,4), coin_seen=best >= 0.86)
        self.game_t += elapsed*SPEED_MULT["slow"]
        time.sleep(.35)
        return self.state(), round(elapsed*1000)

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
            if step.get("watch_bagpipe_coin"):
                st, ms = self.wait_bagpipe_coin(ms)
            else:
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

    def check_assertions(self, step: dict[str, Any], st: dict[str, Any], checkpoint=None) -> tuple[list[str], str | None]:
        warns: list[str] = []
        if st.get("life") == 0 or st.get("scene") == "other":
            return warns, f"battle failed or exited (scene={st.get('scene')}, life={st.get('life')})"
        exp = step.get("expect") or {}
        if exp.get("upper_wall_106"):
            wall = upper_wall_state(checkpoint) if checkpoint is not None and st.get("scene") == "battle_paused" else "unknown"
            if wall == "open":
                return warns, "unlucky: no mountain at (6,0) after stamp"
            if wall != "wall":
                return warns, "unconfirmed mountain at (6,0) after stamp"
        if exp.get("mountain_32"):
            wall = mountain_32_state(checkpoint) if checkpoint is not None and st.get("scene") == "battle_paused" else "unknown"
            if wall == "open":
                return warns, "unlucky: no mountain at (3,2) after the 60 s stamp"
            if wall != "wall":
                warns.append("mountain at (3,2) after the 60 s stamp unconfirmed")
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
            if wait_error == "condition timeout" and step.get("on_timeout") == "unlucky":
                wait_error = f"unlucky: {step.get('id')} condition timeout"
            if wait_error == "condition timeout" and step.get("optional") and step.get("on_timeout") != "warn":
                # An optional selected wait that ran out: close the unit panel so the next step starts
                # from the plain paused view (s156c, Ethan S2 that was not ready in time).
                if self.panel_visible(self.frame()):
                    self.tap(*CLOSE_PANEL_XY)
                    time.sleep(.3)
            if wait_error == "condition timeout" and step.get("on_timeout") == "warn" and self.panel_visible(self.frame()):
                # Act anyway at the time limit (the unit is still selected and the battle paused).
                print(f"  [warn] {step.get('id')}: condition not met in time, acting anyway", flush=True)
                wait_error = None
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
            if "since_id" in step:
                # A random DP wait may have used some of this segment already.
                # Keep enough time for the device animation after a late pickup.
                anchor = next((row for row in reversed(self.log_rows)
                               if row["id"] == step["since_id"]), None)
                if anchor is not None:
                    passed = max(0, round((self.game_t - anchor["game_t"]) * 1000 / speed))
                    ms = max(int(step.get("min_run_ms", 0)), ms - passed)
                    self.wait_log = {"since_id": step["since_id"], "adjusted_ms": ms}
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
        elif op == "stone_budget":
            # Pure observation. Do not advance the battle to fund an optional
            # stone, especially just before selecting Ethan.
            from flag_budget import estimate, progress_px
            frame = self.frame()
            cond = {key: step[key] for key in ("cost", "bar")}
            st = self.add_timer(self.state(frame), frame, cond)
            obs = {key: st.get(key) for key in cond}
            px = progress_px(frame)
            self.wait_log = {"condition": cond, "observed": obs, "dp_meter_px": px}
            if st.get("scene") not in ("battle_running", "battle_paused") or st.get("life") == 0:
                wait_error = "battle exited during stone check"
            elif st.get("scene") != "battle_paused" or st.get("life") != 1 or not self.matches(st, cond):
                wait_error = "skip stone: DP or timing outside window"
            else:
                budget = estimate(obs["cost"], obs["bar"], px, followup=step.get("reserve_at"))
                self.wait_log["flag_budget"] = budget
                if not budget or not budget["fits"]:
                    wait_error = "skip stone: reserve DP for Saileach"
        elif op == "until":
            condition = {k: step[k] for k in ("cost", "enemies", "deploy_left", "timer", "bar", "stone_ready") if k in step}
            if "select" in step:
                # Frame-precise wait (user 2026-12-19): select a unit so the game runs at 0.2x, wait there,
                # then close the panel. Plain waits stop a median 4.5F late (p90 7.5F); selected ones 1-1.5F.
                sx, sy = step["select"]
                st, wait_error = self.wait_condition({**step, "x": sx, "y": sy}, condition, selected=True)
                if self.panel_visible(self.frame()):
                    self.tap(*CLOSE_PANEL_XY)
                    time.sleep(.3)
            else:
                st, wait_error = self.wait_condition(step, condition)
            if wait_error == "condition timeout" and step.get("on_timeout") == "warn":
                # Go on anyway (e.g. retreat even if the enemy was not killed), but say so.
                wait_error = None
                self.wait_log["timed_out"] = True
            elif wait_error == "condition timeout" and step.get("on_timeout") == "unlucky":
                # A random shortfall (e.g. Chilchuck's 4-10 refund) that loses the run if we wait on:
                # stop now so the loop retries the battle instead of playing a lost run out.
                wait_error = f"unlucky: {step.get('id')} condition timeout"
        elif op in ("deploy", "device"):
            if op == "device" and "expect_deploy_drop" not in step:
                step = {**step, "expect_deploy_drop": False}
            st, deploy_ok = self.do_deploy(step)
        elif op == "skill":
            st, skill_ok = self.do_skill(step)
            if st.get("scene") == "battle_running":
                # The fallback press (after a failed selected wait) leaves the battle running; later
                # waits need it paused (v2w02 halted at 111.7 s).
                t0 = time.time()
                st = self.ensure_paused(5)
                self.game_t += time.time() - t0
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
        elif op == "hold":
            # Stop here with the battle paused so the next operation can be set up by hand, then the
            # run resumes with --from (user 2026-12-19: stone drop points must come from the tilted
            # view seen while a card is dragged, not from the front view).
            st = self.shot(step.get("name", step["id"]))
            wait_error = f"hold: {step.get('reason', 'set up the next step by hand')}"
        else:
            raise ValueError(f"Unknown op: {op}")

        checkpoint = self.frame() if {"upper_wall_106", "mountain_32"} & (step.get("expect") or {}).keys() else None
        if step.get("shot"):
            self.shot(str(step["shot"]), f=checkpoint)
        warns, err = self.check_assertions(step, st, checkpoint)
        late = self.wait_log.get("late_s")
        if isinstance(late, float) and late > float(step.get("late_warn_s", 0.3)):
            warns.append(f"already {late:.1f} s past the timer target")
        if self.wait_log.get("timed_out"):
            warns.append(f"wait timed out, went on: {self.wait_log.get('observed')}")
        err = wait_error or err
        if not deploy_ok and err is None:
            err = f"deploy/device did not take effect (cost={st.get('cost')}, deploy_left={st.get('deploy_left')})"
            if step.get("fail_unlucky"):
                # e.g. the first Tragodia (user 2026-12-19): a known random shortfall, retry the battle.
                err = "unlucky: " + err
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
        if err and op == "stone_budget" and err.startswith("skip stone:"):
            clean["error"] = err
        elif err:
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
    entry = dict(mode="start" if args.start else "retry" if args.retry else "loaded" if args.loaded else "resume",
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


def route_retry_error(step, result, error):
    """Keep a mid-battle retry separate from a loss during the last action."""
    if not error or not (step.get("fail_unlucky") or str(error).startswith("unlucky")):
        return error
    enemies = result.get("enemies")
    if (isinstance(enemies, (list, tuple)) and len(enemies) == 2
            and isinstance(enemies[0], int) and enemies[0] >= 56):
        return f"possible clear at {step['id']}: {error}"
    # A leak while Kal'tsit was selected left a black transition frame.
    # v2loop2.sh re-enters from the contract menu on 'battle exited'.
    if (result.get("scene") not in ("battle_paused", "battle_running")
            or result.get("life") == 0 or "battle exited" in str(error)):
        return f"battle exited at {step['id']} ({result.get('scene')}): {error}"
    if str(error).startswith("unlucky"):
        return error
    return f"unlucky: {step['id']} {error}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan", type=Path)
    ap.add_argument("--profile", type=Path, default=DEFAULT_PROFILE, help="MuMu profile JSON (1600x900)")
    ap.add_argument("--start", action="store_true", help="Click Operation Start and pause at t=0")
    ap.add_argument("--retry", action="store_true", help="In-battle retry and pause at t=0")
    ap.add_argument("--loaded", action="store_true", help="Retry was already pressed: wait for the new battle and pause at t=0")
    ap.add_argument("--pre-retry", dest="pre_retry", action="store_true", help="On an unlucky stop, press retry before exiting")
    ap.add_argument("--from", dest="from_id", default=None, help="Start from step id (inclusive)")
    ap.add_argument("--to", dest="to_id", default=None, help="Stop after step id (inclusive)")
    ap.add_argument("--out", type=Path, default=ROOT / "tmp/cc/play")
    args = ap.parse_args()

    plan = load_plan(args.plan)
    steps: list[dict[str, Any]] = plan["steps"]
    runner = Runner(args.profile.resolve(), args.out)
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
        elif args.loaded:
            st = runner.start_battle("loaded")
            print("LOADED:", json.dumps({k: v for k, v in st.items() if k != "cards"}, ensure_ascii=False), flush=True)

        active = args.from_id is None
        skipped: set[str] = set()
        for step in steps:
            sid = str(step["id"])
            if not active:
                if sid == args.from_id:
                    active = True
                else:
                    continue
            if sid in skipped:
                print(json.dumps({"id": sid, "skipped": True}, ensure_ascii=False), flush=True)
                if args.to_id is not None and sid == args.to_id:
                    break
                continue
            res, err = runner.execute_step(step)
            if err:
                err = route_retry_error(step, res, err)
                res["error"] = err
            print(json.dumps(res, ensure_ascii=False), flush=True)
            if not err and step.get("skip_on_success"):
                # A confirmed early stone consumes its later fallback only.
                skipped.update(str(x) for x in step["skip_on_success"])
            if (err and step.get("optional")
                    and not str(err).startswith(("unlucky", "battle exited", "possible clear"))):
                # An optional step that cannot be done is dropped, with the steps that depend on it.
                print(f"SKIP optional {sid}: {err}", file=sys.stderr, flush=True)
                skipped.update(str(x) for x in step.get("skip_on_fail", []))
                err = None
            if err:
                print(f"HALT at {sid}: {err}", file=sys.stderr, flush=True)
                if args.pre_retry and str(err).startswith("unlucky"):
                    # Start the next battle loading now, while this process and the recorder wind down
                    # (user 2026-12-19: shorten the time from the cut to the next try).
                    runner.press_retry()
                    print("PRE-RETRY pressed", file=sys.stderr, flush=True)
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

