"""Offline tests for daily_missions.py against a fake mission screen (frames built from the real UI templates)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from daily_farm import REF_H, REF_W, ScreenDetector
from daily_missions import TAP, DailyMissions

DET = ScreenDetector()


def paste_box(bgr: np.ndarray, name: str) -> None:
    x0, y0, x1, y1 = DET.boxes[name]
    bgr[y0:y1, x0:x1] = DET.templates[name]


def near(xy: tuple[int, int], target: tuple[int, int], tol: int = 25) -> bool:
    return abs(xy[0] - target[0]) <= tol and abs(xy[1] - target[1]) <= tol


class FakeMissions:
    def __init__(self, daily: bool = True, weekly: bool = True, screen: str = "home", dialogs: int = 1):
        self.ready = {"daily": daily, "weekly": weekly}
        self.screen, self.tab, self.dialogs = screen, "daily", dialogs
        self.left = 0
        self.claimed: list[str] = []
        self.taps: list[tuple[str, tuple[int, int]]] = []
        self.unknown_taps: list[tuple[str, tuple[int, int]]] = []

    def capture_full(self) -> np.ndarray:
        bgr = np.full((REF_H, REF_W, 3), 60, dtype=np.uint8)
        if self.screen == "home":
            paste_box(bgr, "home")
        elif self.screen == "missions":
            paste_box(bgr, f"mission_{self.tab}_on")
            if self.ready[self.tab]:
                paste_box(bgr, "mission_collect")
        elif self.screen == "item_dialog":
            paste_box(bgr, "item_dialog")
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

    def click_rel(self, rx: float, ry: float) -> None:
        xy = (round(rx * REF_W), round(ry * REF_H))
        s = self.screen
        self.taps.append((s, xy))
        if s == "home" and near(xy, TAP["home_missions"]):
            self.screen, self.tab = "missions", "daily"
        elif s == "missions" and near(xy, TAP["tab_daily"]):
            self.tab = "daily"
        elif s == "missions" and near(xy, TAP["tab_weekly"]):
            self.tab = "weekly"
        elif s == "missions" and near(xy, TAP["collect_all"]) and self.ready[self.tab]:
            self.ready[self.tab] = False
            self.claimed.append(self.tab)
            self.screen, self.left = "item_dialog", self.dialogs
        elif s == "missions" and near(xy, TAP["back"]):
            self.screen = "home"
        elif s == "item_dialog" and near(xy, TAP["item_dialog_ok"]):
            self.left -= 1
            if self.left <= 0:
                self.screen = "missions"
        else:
            self.unknown_taps.append((s, xy))


def make(game: FakeMissions) -> DailyMissions:
    t = [0.0]

    def sleep(s: float) -> None:
        t[0] += s

    return DailyMissions(game, DET, sleep=sleep, clock=lambda: t[0], poll_s=0.5)


class TestMissions(unittest.TestCase):
    def test_both_tabs(self) -> None:
        g = FakeMissions()
        res = make(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(res.claimed, {"daily": True, "weekly": True})
        self.assertEqual(g.claimed, ["daily", "weekly"])
        self.assertEqual(g.screen, "home")
        self.assertEqual(g.unknown_taps, [])

    def test_nothing_to_claim(self) -> None:
        g = FakeMissions(daily=False, weekly=False)
        res = make(g).run()
        self.assertEqual(res.claimed, {"daily": False, "weekly": False})
        self.assertEqual(g.unknown_taps, [])

    def test_weekly_only_and_two_dialogs(self) -> None:
        g = FakeMissions(daily=False, dialogs=2)
        res = make(g).run()
        self.assertEqual(res.status, "ok", res.reason)
        self.assertEqual(res.claimed, {"daily": False, "weekly": True})

    def test_start_on_mission_screen(self) -> None:
        g = FakeMissions(screen="missions")
        res = make(g).run()
        self.assertEqual(res.claimed, {"daily": True, "weekly": True})

    def test_unknown_start_screen(self) -> None:
        g = FakeMissions(screen="blank")
        res = make(g).run()
        self.assertEqual(res.status, "needs_attention")
        self.assertEqual(g.taps, [])


if __name__ == "__main__":
    unittest.main()
