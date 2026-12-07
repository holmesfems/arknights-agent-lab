"""Offline tests for daily_all.py (step order, stop on a non-home screen) and event_farm helpers."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import daily_all
from daily_all import STEPS, DailyAll
from daily_farm import REF_H, REF_W, ScreenDetector
from event_farm import active_events, parse_stock

DET = ScreenDetector()


@dataclass
class Res:
    status: str = "ok"
    reason: str = ""
    screenshots: list = field(default_factory=list)


class FakeBe:
    def __init__(self) -> None:
        self.home = True

    def capture_full(self) -> np.ndarray:
        bgr = np.full((REF_H, REF_W, 3), 60, dtype=np.uint8)
        if self.home:
            x0, y0, x1, y1 = DET.boxes["home"]
            bgr[y0:y1, x0:x1] = DET.templates["home"]
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def factory(calls: list, name: str, status: str = "ok", leave_home: bool = True):
    class Runner:
        def __init__(self, be, *a, **k):
            self.be = be

        def run(self, **k):
            calls.append(name)
            self.be.home = leave_home
            return Res(status=status)

    return Runner


def make(be: FakeBe, calls: list, overrides: dict | None = None) -> DailyAll:
    names = ("annihilation", "base", "recruit", "shop", "missions")
    f = {n: factory(calls, n) for n in names}
    f.update(overrides or {})
    a = DailyAll(be, DET, None, now=lambda: datetime(2030, 1, 1, tzinfo=timezone.utc), factories=f)
    return a


class TestDailyAll(unittest.TestCase):
    def test_order_without_event(self) -> None:
        calls: list = []
        out = make(FakeBe(), calls).run()
        self.assertEqual(calls, ["annihilation", "base", "recruit", "shop", "missions"])
        self.assertEqual(out["steps"]["farm"]["status"], "needs_human")  # no event active in 2030
        self.assertEqual(out["status"], "needs_attention")

    def test_stops_off_home(self) -> None:
        calls: list = []
        out = make(FakeBe(), calls, {"base": factory(calls, "base", "needs_attention", leave_home=False)}).run({"farm"})
        self.assertEqual(calls, ["annihilation", "base"])
        self.assertEqual(out["status"], "stopped")
        self.assertEqual(out["steps"]["stopped_after"], "base")

    def test_human_step_continues_on_home(self) -> None:
        calls: list = []
        out = make(FakeBe(), calls, {"annihilation": factory(calls, "annihilation", "needs_human")}).run({"farm"})
        self.assertEqual(calls, ["annihilation", "base", "recruit", "shop", "missions"])
        self.assertEqual(out["status"], "needs_attention")

    def test_skip(self) -> None:
        calls: list = []
        make(FakeBe(), calls).run({"annihilation", "farm", "shop"})
        self.assertEqual(calls, ["base", "recruit", "missions"])
        self.assertEqual(set(STEPS), {"annihilation", "farm", "base", "recruit", "shop", "missions"})


class TestEventHelpers(unittest.TestCase):
    def test_parse_stock(self) -> None:
        self.assertEqual(parse_stock("189"), 189)
        self.assertEqual(parse_stock(" 1 75 "), 175)
        self.assertIsNone(parse_stock(""))

    def test_active_events_by_end_time(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "xx"
            d.mkdir()
            (d / "event.json").write_text(json.dumps({"name": "X", "battle_end": "2026-12-16T03:59:00+08:00"}), encoding="utf-8")
            self.assertEqual(len(active_events(datetime(2026, 12, 15, 10, tzinfo=timezone.utc), Path(td))), 1)
            # within the 1h margin before the end -> not active
            self.assertEqual(len(active_events(datetime(2026, 12, 15, 19, 30, tzinfo=timezone.utc), Path(td))), 0)

    def test_ds_registered(self) -> None:
        evs = active_events(datetime(2026, 12, 8, tzinfo=timezone.utc))
        self.assertIn("星星不愿入睡", [e["name"] for e in evs])


if __name__ == "__main__":
    unittest.main()
