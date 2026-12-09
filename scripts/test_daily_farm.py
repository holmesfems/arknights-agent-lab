"""Offline tests for daily_farm.py: parsing, planning, screen detection and the
full flow against a fake game (frames are built from the real UI templates)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Any, Sequence

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import daily_farm as dfm
from daily_farm import (
    TAP,
    DailyFarm,
    ScreenDetector,
    StageNumbers,
    derive_per_run,
    guard_start,
    parse_int,
    parse_sanity,
    plan_count,
    warn_banner_ratio,
    wheel_step,
    wheel_tap_y,
)

DET = ScreenDetector()


def canvas() -> np.ndarray:
    return np.full((dfm.REF_H, dfm.REF_W, 3), 60, dtype=np.uint8)


def paste(bgr: np.ndarray, name: str, dim: float = 1.0) -> None:
    x0, y0, x1, y1 = DET.boxes[name]
    bgr[y0:y1, x0:x1] = (DET.templates[name].astype(float) * dim).astype(np.uint8)


class TestParsing(unittest.TestCase):
    def test_parse_sanity(self) -> None:
        self.assertEqual(parse_sanity("204 / 205"), (204, 205))
        self.assertEqual(parse_sanity("16/205"), (16, 205))
        self.assertIsNone(parse_sanity(""))
        self.assertIsNone(parse_sanity("204"))  # no cap -> not the stage counter

    def test_parse_int(self) -> None:
        self.assertEqual(parse_int("-168"), 168)
        self.assertEqual(parse_int("- 21"), 21)
        self.assertIsNone(parse_int("abc"))

    def test_plan_count(self) -> None:
        self.assertEqual(plan_count(204, 21), 9)
        self.assertEqual(plan_count(16, 21), 0)
        self.assertEqual(plan_count(205, 6), 10)  # capped per sortie
        self.assertEqual(plan_count(204, 21, runs_left=3), 3)
        self.assertEqual(plan_count(204, 21, runs_left=0), 0)

    def test_wheel(self) -> None:
        self.assertEqual(wheel_step(1, 8), 2)
        self.assertEqual(wheel_step(9, 8), -1)
        self.assertEqual(wheel_step(10, 1), -2)
        self.assertEqual(wheel_tap_y(0), dfm.WHEEL_CENTER_Y)
        self.assertEqual(wheel_tap_y(2), dfm.WHEEL_CENTER_Y - 2 * dfm.WHEEL_ROW_H)

    def test_derive_per_run(self) -> None:
        self.assertEqual(derive_per_run(189, 168), 21)
        self.assertEqual(derive_per_run(21, 21), 21)  # already x1
        self.assertIsNone(derive_per_run(189, 170))  # 19 does not divide 189
        self.assertIsNone(derive_per_run(168, 189))  # went up: misread

    def test_vote(self) -> None:
        self.assertEqual(dfm.vote([42, None, 42, None], 2), 42)
        self.assertIsNone(dfm.vote([42, None, None, None], 2))  # too few readings
        self.assertIsNone(dfm.vote([42, 12, None, None], 1))  # tie -> unreadable
        self.assertEqual(dfm.vote([189, 189, 89, None], 2), 189)
        self.assertEqual(dfm.vote([(19, 205), None], 1), (19, 205))
        self.assertIsNone(dfm.vote([(19, 205), (79, 205)], 1))

    def test_guard(self) -> None:
        ok = StageNumbers(sanity=184, cap=205, cost=168)
        self.assertIsNone(guard_start(ok, 8, 21))
        self.assertIn("sanity", guard_start(StageNumbers(None, None, 168), 8, 21))
        self.assertIn("!=", guard_start(ok, 7, 21))
        self.assertIn(">", guard_start(StageNumbers(184, 205, 210), 10, 21))


class TestDetector(unittest.TestCase):
    def test_each_screen_alone(self) -> None:
        for name in dfm.SCREEN_ORDER:
            bgr = canvas()
            paste(bgr, name)
            self.assertEqual(DET.classify(bgr), name, name)

    def test_blank_and_dimmed_are_unknown(self) -> None:
        self.assertEqual(DET.classify(canvas()), "unknown")
        bgr = canvas()
        paste(bgr, "stage", dim=0.4)
        self.assertEqual(DET.classify(bgr), "unknown")

    def test_overlay_priority(self) -> None:
        bgr = canvas()
        paste(bgr, "stage")
        paste(bgr, "quicknav")
        self.assertEqual(DET.classify(bgr), "quicknav")

    def test_warn_banner(self) -> None:
        bgr = canvas()
        self.assertLess(warn_banner_ratio(bgr), 0.1)
        x0, y0, x1, y1 = dfm.WARN_BANNER_BOX
        bgr[y0:y1, x0:x1] = (0, 215, 255)  # BGR yellow
        self.assertGreater(warn_banner_ratio(bgr), 0.9)


class FakeGame:
    """Minimal state machine of the screens daily_farm walks through."""

    def __init__(self, sanity: int = 204, per_run: int = 21, count: int = 9, auto: bool = True, screen: str = "home"):
        self.sanity, self.per_run, self.count, self.auto = sanity, per_run, count, auto
        self.screen = screen
        self.wheel_open = False
        self.battle_frames = 0
        self.runs = 0
        self.taps: list[tuple[int, int]] = []
        # taps of 开始行动 the game ignores (as it sometimes does on MuMu)
        self.swallow = {"stage_start": 0, "squad_start": 0}

    # backend interface -------------------------------------------------
    def get_size(self) -> tuple[int, int]:
        return dfm.REF_W, dfm.REF_H

    def capture_full(self) -> np.ndarray:
        bgr = canvas()
        if self.screen == "battle":
            self.battle_frames -= 1
            if self.battle_frames <= 0:
                self.sanity -= self.count * self.per_run
                self.runs += self.count
                self.screen = "result"
        if self.screen in ("home", "terminal", "squad", "battle", "result", "quicknav"):
            paste(bgr, self.screen)
        elif self.screen == "stage":
            paste(bgr, "stage", dim=0.4 if self.wheel_open else 1.0)
            x0, y0, x1, y1 = dfm.AUTO_BOX_CENTER
            bgr[y0:y1, x0:x1] = 255 if self.auto else 30
        # "restore" (sanity-restore dialog) renders as an unknown screen
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

    def click_rel(self, rx: float, ry: float, hold_ms: float = 18.0, force: bool = False) -> dict[str, Any]:
        x, y = round(rx * dfm.REF_W), round(ry * dfm.REF_H)
        self.taps.append((x, y))
        s = self.screen
        if s == "home" and (x, y) == TAP["home_sanity_panel"]:
            self.screen = "terminal"
        elif s == "terminal" and (x, y) == TAP["terminal_last_battle"]:
            self.screen = "stage"
        elif s == "stage" and self.wheel_open:
            if x == dfm.WHEEL_X:
                rows = round((dfm.WHEEL_CENTER_Y - y) / dfm.WHEEL_ROW_H)
                self.count = max(1, min(10, self.count + rows))  # unaffordable counts are selectable
            elif (x, y) == TAP["wheel_close"]:
                self.wheel_open = False
        elif s == "stage":
            if (x, y) == TAP["stage_count"] and self.auto:
                self.wheel_open = True
            elif (x, y) == TAP["stage_auto_toggle"]:
                self.auto = not self.auto
            elif (x, y) == TAP["stage_start"]:
                if self.swallow["stage_start"] > 0:
                    self.swallow["stage_start"] -= 1
                else:
                    self.screen = "squad" if self.count * self.per_run <= self.sanity else "restore"
            elif (x, y) == TAP["nav_home_button"]:
                self.screen = "quicknav"
        elif s == "squad" and (x, y) == TAP["squad_start"]:
            if self.swallow["squad_start"] > 0:
                self.swallow["squad_start"] -= 1
            else:
                self.screen, self.battle_frames = "battle", 5
        elif s == "result" and (x, y) == TAP["result_continue"]:
            self.screen = "stage"
        elif s == "quicknav" and (x, y) == TAP["nav_home_item"]:
            self.screen = "home"
        return {"x": x, "y": y}


class FakeOcr:
    def __init__(self, game: FakeGame, sanity_lie: int = 0):
        self.game = game
        self.sanity_lie = sanity_lie

    def read(self, images: Sequence[np.ndarray]) -> list[str]:
        g = self.game
        n_san = len(dfm.OCR_VARIANTS["sanity"])
        n_cost = len(dfm.OCR_VARIANTS["cost"])
        assert len(images) == n_san + n_cost
        cost = [f"-{g.count * g.per_run}"] * n_cost
        cost[0] = ""  # one variant misses, as Windows OCR does
        return [f"{g.sanity + self.sanity_lie} / 205"] * n_san + cost


def make_farm(game: FakeGame, ocr: FakeOcr | None = None) -> DailyFarm:
    t = [0.0]

    def sleep(s: float) -> None:
        t[0] += s

    return DailyFarm(game, ocr or FakeOcr(game), DET, save_dir=None, sleep=sleep, clock=lambda: t[0])


class TestFlow(unittest.TestCase):
    def test_full_run_spends_sanity_in_one_sortie(self) -> None:
        g = FakeGame(sanity=204, count=9)
        res = make_farm(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(res.per_run, 21)
        self.assertEqual(g.runs, 9)
        self.assertEqual(g.sanity, 15)
        self.assertEqual(g.screen, "home")
        self.assertEqual(g.taps.count(TAP["stage_start"]), 1)

    def test_count_starts_at_one(self) -> None:
        g = FakeGame(sanity=184, count=1, screen="stage")
        res = make_farm(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(g.runs, 8)
        self.assertEqual(res.sorties[0]["cost"], 168)

    def test_max_runs_splits(self) -> None:
        g = FakeGame(sanity=204, count=9, screen="stage")
        res = make_farm(g).run(max_runs=3)
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(g.runs, 3)
        self.assertEqual(res.reason, "max runs reached")

    def test_dry_run_never_presses_start(self) -> None:
        g = FakeGame(sanity=204, count=3)
        res = make_farm(g).run(dry_run=True)
        self.assertEqual(res.status, "ok", res.reason)
        self.assertNotIn(TAP["stage_start"], g.taps)
        self.assertEqual(g.count, 9)  # wheel was set to the planned count
        self.assertEqual(g.runs, 0)

    def test_low_sanity_does_nothing(self) -> None:
        g = FakeGame(sanity=16, count=8)
        res = make_farm(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertNotIn(TAP["stage_start"], g.taps)
        self.assertEqual(res.reason, "sanity below one run")

    def test_auto_off_is_switched_on(self) -> None:
        g = FakeGame(sanity=42, count=1, auto=False, screen="stage")
        res = make_farm(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(g.runs, 2)

    def test_misread_sanity_stops_on_restore_dialog(self) -> None:
        # OCR claims 40 more sanity than there is -> the planned count is unaffordable,
        # the game shows the restore dialog; the farm must stop without tapping it.
        g = FakeGame(sanity=150, count=1, screen="stage")
        farm = make_farm(g, FakeOcr(g, sanity_lie=40))
        res = farm.run()
        self.assertEqual(res.status, "needs_attention")
        self.assertEqual(g.screen, "restore")
        self.assertEqual(g.taps[-1], TAP["stage_start"])  # nothing tapped after the dialog appeared

    def test_swallowed_squad_start_is_retried(self) -> None:
        g = FakeGame(sanity=204, count=9)
        g.swallow["squad_start"] = 2
        res = make_farm(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(g.runs, 9)
        self.assertEqual(g.taps.count(TAP["squad_start"]), 3)
        self.assertEqual(g.taps.count(TAP["stage_start"]), 1)

    def test_squad_start_gives_up(self) -> None:
        g = FakeGame(sanity=204, count=9)
        g.swallow["squad_start"] = 99
        res = make_farm(g).run()
        self.assertEqual(res.status, "needs_attention")
        self.assertIn("squad 开始行动", res.reason)
        self.assertEqual(g.taps.count(TAP["squad_start"]), dfm.START_TAPS)
        self.assertEqual(g.runs, 0)

    def test_swallowed_stage_start_is_retried(self) -> None:
        g = FakeGame(sanity=204, count=9)
        g.swallow["stage_start"] = 1
        res = make_farm(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(g.runs, 9)
        self.assertEqual(g.taps.count(TAP["stage_start"]), 2)

    def test_stage_start_gives_up(self) -> None:
        g = FakeGame(sanity=204, count=9)
        g.swallow["stage_start"] = 99
        res = make_farm(g).run()
        self.assertEqual(res.status, "needs_attention")
        self.assertIn("stage 开始行动", res.reason)
        self.assertEqual(g.taps.count(TAP["stage_start"]), dfm.START_TAPS)
        self.assertNotIn(TAP["squad_start"], g.taps)

    def test_unknown_start_screen(self) -> None:
        g = FakeGame(screen="restore")
        res = make_farm(g).run()
        self.assertEqual(res.status, "needs_attention")
        self.assertEqual(g.taps, [])


if __name__ == "__main__":
    unittest.main()
