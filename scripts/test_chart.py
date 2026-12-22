"""Tests for battle charts (issue #20). No game, no real waiting: the fake game has its own clock."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cv_files import read_image
from ak_backend import GameBackend
from battle_clock import BarClock, BattleClock, SpawnMarks, appearances, common_marks
from chart import (FAILED, INDETERMINATE, MISSED, OK, SKIPPED, ChartError, Observation, Progress, Sighting, decide, judge_time,
                   load_chart, settle, validate)
from chart_device import Board, DeviceOps, missing_marks, rehearse, scene_problems, screen_reader
from chart_ops import METHODS, Method, choose_method, methods_from_profile, run_chart
from chart_sim import SimOps
from scene_match import Scene, Scenes, build, check_run, load_run, load_scenes, save_run, save_scene, split_frames
from step_ctrl import DEFAULT_BUTTONS

SAMPLE = Path(__file__).resolve().parent / "testdata" / "sample.chart.json"
COST = {"A": 10, "B": 8, "C": 3}
START_DP = 8
SP_FRAMES = 300  # a skill is ready this long after the deploy


def chart_of(*steps: dict[str, Any], **kw: Any) -> Any:
    return load_chart({"format": "chart/1", "stage": "T", "steps": list(steps), **kw})


def sample() -> Any:
    return load_chart(json.loads(SAMPLE.read_text(encoding="utf-8")))


# ----------------------------------------------------------------------------- fakes


def project(c: float, r: float, tilted: bool) -> tuple[float, float]:
    """The fake camera, in 1600x900 pixels."""
    w = 1 - 0.03 * r - (0.02 * c if tilted else 0)
    return (260 + 110 * c - 12 * r + (40 if tilted else 0)) / w, (170 + 85 * r + (3 * c - 25 if tilted else 0)) / w


def board(**kw: Any) -> Board:
    tiles = [[0, 0], [7, 0], [7, 4], [0, 4]]
    return Board({"ref_size": [1600, 900],
                  "views": {v: {"tiles": tiles, "px": [project(*t, v == "tilted") for t in tiles]} for v in ("normal", "tilted")}, **kw})


class FakeGame(GameBackend):
    """Reacts to taps and drags at screen positions. Time passes only with inputs, captures and sleeps."""

    def __init__(self, size: tuple[int, int] = (1600, 900), hand: str = "ABC", start_dp: int = START_DP, tap_ms: float = 40.0) -> None:
        self.size, self.hand, self.start_dp, self.tap_ms = size, list(hand), start_dp, tap_ms
        self.wall_s = 0.0
        self.frames = 0.0
        self.running, self.fast = False, False
        self.spent = 0
        self.units: dict[str, tuple[tuple[int, int], int]] = {}
        self.selected: tuple[str, str] | None = None
        self.dropping: tuple[str, tuple[int, int], tuple[float, float]] | None = None
        self.done: list[tuple[str, str, Any, int]] = []  # op, name, tile/facing, frame
        self.paused_inputs: list[bool] = []
        self.ignore_drags = False
        self.lose_taps: list[int] = []  # numbers of pause taps that get lost
        self.pause_taps = 0
        self.hide_bar = False
        self.recovery = 1.0
        self.debt: Any = lambda frame: False  # when the cost is below zero
        self.boost: dict[str, float] = {}  # units that change the recovery
        self.progress = 0.0  # recovered cost
        self.speeds: set[str] = set()

    # -- time
    def pass_ms(self, ms: float) -> None:
        self.wall_s += ms / 1000
        if self.running:
            self.speeds.add(self.speed())
            first = self.frame
            self.frames += ms / 1000 * 30 * {"slow": 0.2, "1x": 1, "2x": 2}[self.speed()]
            for i in range(first, self.frame):
                rate = self.recovery * (0.5 if self.debt(i) else 1) * float(np.prod([self.boost.get(n, 1) for n in self.units]))
                self.progress += rate / 30

    def speed(self) -> str:
        return "slow" if self.selected else "2x" if self.fast else "1x"

    @property
    def frame(self) -> int:
        return int(self.frames + 1e-9)

    @property
    def dp(self) -> int:
        return self.start_dp + self.frame // 30 - self.spent

    # -- screen
    def card_x(self, i: int) -> float:
        return 1546 - 145 * (len(self.hand) - 1 - i)

    def get_size(self) -> tuple[int, int]:
        return self.size

    def capture_full(self) -> np.ndarray:
        self.pass_ms(9)
        return np.zeros((2, 2, 3), np.uint8)

    def read(self, _frame: Any, hand: bool) -> dict[str, Any]:
        unit = self.selected and self.selected[0] == "unit"
        st = {"scene": "battle_running" if self.running else "battle_paused", "cost": -2 if self.debt(self.frame) else self.dp, "enemies": [0, 9], "life": 3,
              "deploy_left": 6 - len(self.units), "speed": self.speed(), "panel_open": bool(unit),
              "bar_width": None if self.hide_bar else self.bar_width(),
              "skill_ready": bool(unit) and self.ready(self.selected[1])}  # type: ignore[index]
        if hand:
            st["cards"] = [{"x": self.card_x(i), "name": n, "sure": True, "ready": self.dp >= COST[n]} for i, n in enumerate(self.hand)]
        return st

    def bar_width(self) -> int:
        return min(151, max(0, round((self.progress + 1e-9) % 1.0 * 155.82 - 4.8)))

    def ready(self, name: str) -> bool:
        return self.frame - self.units[name][1] >= SP_FRAMES

    # -- input
    def _tile_at(self, x: float, y: float, tilted: bool) -> tuple[int, int] | None:
        for c in range(8):
            for r in range(5):
                px, py = project(c, r, tilted)
                if abs(px - x) < 25 and abs(py - y) < 20:
                    return c, r
        return None

    def click_rel(self, rx: float, ry: float, hold_ms: float = 18.0, force: bool = False) -> dict[str, Any]:
        self.pass_ms(self.tap_ms)
        x, y = round(rx * self.size[0]) / self.size[0] * 1600, round(ry * self.size[1]) / self.size[1] * 900

        def on(px: float, py: float) -> bool:
            return abs(px - x) < 30 and abs(py - y) < 25

        if on(1512, 58.5):
            self.pause_taps += 1
            if self.pause_taps not in self.lose_taps:
                self.running = not self.running
        elif on(1400, 58.5):
            self.fast = not self.fast
        elif y > 730:
            self.selected = next((("card", n) for i, n in enumerate(self.hand) if abs(self.card_x(i) - x) < 60), None)
        elif self.selected and self.selected[0] == "unit" and on(1036, 486):
            name = self.selected[1]
            if self.ready(name):
                self._log("skill", name, None)
                self.units[name] = (self.units[name][0], self.frame)
                self.selected = None
        elif self.selected and self.selected[0] == "unit" and on(755, 285):
            name = self.selected[1]
            self._log("retreat", name, None)
            del self.units[name]
            self.hand.append(name)
            self.selected = None
        elif on(1550, 250):
            self.selected = None
        elif self.running and not self.selected:
            tile = self._tile_at(x, y, False)
            self.selected = next((("unit", n) for n, (t, _) in self.units.items() if t == tile), None)
        return {}

    def drag_rel(self, rx0: float, ry0: float, rx1: float, ry1: float, duration_ms: float = 320.0, **_: Any) -> dict[str, Any]:  # type: ignore[override]
        self.pass_ms(duration_ms)
        if self.ignore_drags:
            return {}
        x0, y0, x1, y1 = rx0 * 1600, ry0 * 900, rx1 * 1600, ry1 * 900
        if y0 > 730:
            name = next(n for i, n in enumerate(self.hand) if abs(self.card_x(i) - x0) < 60)
            tile = self._tile_at(x1, y1, True)
            if tile and self.dp >= COST[name]:
                self.dropping = (name, tile, (x1, y1))
        elif self.dropping:
            name, tile, _ = self.dropping
            dx, dy = x1 - x0, y1 - y0
            facing = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")
            self._log("deploy", name, (tile, facing))
            self.spent += COST[name]
            self.units[name] = (tile, self.frame)
            self.hand.remove(name)
            self.selected = self.dropping = None
        return {}

    def _log(self, op: str, name: str, extra: Any) -> None:
        self.done.append((op, name, extra, self.frame))
        self.paused_inputs.append(not self.running)

    def actions(self) -> list[tuple[str, str, Any]]:
        return [a[:3] for a in self.done]


def device(game: FakeGame, **kw: Any) -> DeviceOps:
    cfg = {"buttons": dict(DEFAULT_BUTTONS), "hold_ms": 18.0, "profile": {}}
    return DeviceOps(game, cfg, board(), game.read, wall=lambda: game.wall_s, sleep_ms=game.pass_ms, **kw)


def fake_simulate(plan: dict[str, Any], until: float, samples: list[float], hz: int, start_dp: int = START_DP) -> dict[str, Any]:
    """The same small game as FakeGame, in the shape of battle.simulate()."""
    frames, errors, units, spent = [], [], {}, 0
    events = {round(e["t"] * 30): [] for e in plan["events"]}
    for e in plan["events"]:
        events[round(e["t"] * 30)].append(e)
    wanted = {round(s * 30): s for s in samples}
    for i in range(round(until * 30) + 1):
        dp = start_dp + i // 30 - spent
        for e in events.get(i, []):
            n = e["name"]
            if e["op"] == "deploy" and dp >= COST[n] and n not in units:
                spent, dp = spent + COST[n], dp - COST[n]
                units[n] = i
            elif e["op"] == "skill" and i - units.get(n, i) >= SP_FRAMES:
                units[n] = i
            elif e["op"] == "retreat" and n in units:
                del units[n]
            else:
                errors.append({"t": i / 30, "reason": f"cannot {e['op']} {n}"})
                return {"frames": frames, "errors": errors}
        if i in wanted:
            frames.append({"t": wanted[i], "dp": dp, "kills": 0, "life": 3, "slots": 6 - len(units),
                           "units": {n: {"sp": i - s, "need": SP_FRAMES, "active": False} for n, s in units.items()}})
    return {"frames": frames, "errors": errors}


# ----------------------------------------------------------------------------- the chart itself


class TestDecide(unittest.TestCase):
    def play(self, chart: Any, seen: list[Observation], results: dict[str, str] | None = None) -> tuple[list[Any], Progress]:
        """Feed observations; every action succeeds unless `results` says otherwise."""
        out, progress = [], Progress()
        for obs in seen:
            while True:
                d, progress = decide(chart, progress, obs)
                if d.kind != "act":
                    out.append(d.kind)
                    break
                out.append(d.step["id"])
                progress = settle(chart, progress, (results or {}).get(d.step["id"], OK), obs.time)
        return out, progress

    def test_dp_boundary(self) -> None:
        c = chart_of({"id": "s", "when": ["dp>=15"], "op": "deploy", "name": "A", "pos": [1, 1]})
        self.assertEqual(self.play(c, [Observation(dp=14), Observation(dp=None), Observation(dp=15)])[0], ["wait", "wait", "s", "done"])

    def test_same_observations_same_actions(self) -> None:
        def seen(dp6: int) -> list[Observation]:
            return [Observation(time=t, dp=dp, ready={"A": t >= 12}) for t, dp in ((0, 9), (2, 10), (6, dp6), (12, 20), (20.2, 28), (21.7, 29))]

        full = ["wait", "a_in", "wait", "b_in", "wait", "a_skill", "wait", "a_out", "wait", "b_out", "done"]
        for _ in range(2):
            self.assertEqual(self.play(sample(), seen(15))[0], full)
        out, progress = self.play(sample(), seen(14))
        self.assertNotIn("b_in", out)
        self.assertNotIn("b_out", out)
        self.assertEqual(progress.result_of("b_in").result, SKIPPED)

    def test_failure_is_not_success(self) -> None:
        steps = [{"id": "a", "op": "deploy", "name": "A", "pos": [1, 1]}, {"id": "b", "op": "skill", "name": "A"}]
        out, progress = self.play(chart_of(*steps), [Observation(time=0)], {"a": FAILED})
        self.assertEqual(out, ["a", "stop"])
        self.assertIn("a: failed", progress.stopped)
        # A planned alternative: b only if a failed.
        steps = [{**steps[0], "on_fail": "next"}, {"id": "b", "if": ["failed(a)"], "op": "deploy", "name": "B", "pos": [1, 1]}]
        self.assertEqual(self.play(chart_of(*steps), [Observation(time=0)], {"a": FAILED})[0], ["a", "b", "done"])
        self.assertEqual(self.play(chart_of(*steps), [Observation(time=0)])[0], ["a", "done"])

    def test_action_is_repeated_until_settled(self) -> None:
        c = chart_of({"id": "a", "op": "skill", "name": "A"})
        first, p = decide(c, Progress(), Observation())
        second, p2 = decide(c, p, Observation())
        self.assertEqual((first.step["id"], p), (second.step["id"], p2))

    def test_goto_and_deadline(self) -> None:
        c = chart_of({"id": "a", "if": ["dp>=15"], "else": {"goto": "c"}, "op": "skill", "name": "A"},
                     {"id": "b", "op": "skill", "name": "B"},
                     {"id": "c", "when": ["killed>=3"], "by": 10, "on_late": "next", "op": "skill", "name": "C"})
        self.assertEqual(self.play(c, [Observation(time=1, dp=14, killed=3)])[0], ["c", "done"])
        self.assertEqual(self.play(c, [Observation(time=1, dp=15, killed=0), Observation(time=10.1, killed=0)])[0], ["a", "b", "wait", "done"])

    def test_enemy_trigger(self) -> None:
        c = chart_of({"id": "w", "after_enemy": ["bird", "30F"], "precision": "3F", "op": "skill", "name": "A"})
        d, _ = decide(c, Progress(), Observation(time=50))
        self.assertEqual((d.kind, d.waiting_for), ("wait", ("seen(bird)",)))
        for ago, err, kind in ((0.5, 0, "wait"), (0.95, 0, "act"), (0.95, 0.06, "wait")):
            d, _ = decide(c, Progress(), Observation(time=None, seen={"bird": Sighting(ago, err)}))
            self.assertEqual((d.kind, d.target), (kind, 1.0), (ago, err))
        d, p = decide(c, Progress(), Observation(time=50, seen={"bird": Sighting(missed=True)}))
        self.assertEqual((d.kind, p.records[0].result), ("stop", INDETERMINATE))

    def test_validation(self) -> None:
        def errs(**kw: Any) -> str:
            return " ".join(validate({"format": "chart/1", "steps": [{"id": "x", "op": "retreat", "name": "A", **kw}]}))

        self.assertEqual(errs(at=1, precision="1F"), "")
        self.assertIn("pixels", errs(card_x=30))
        self.assertIn("pixels", errs(timeout_ms=30))
        self.assertIn("precision needs at", errs(precision="1F"))
        self.assertIn("precision must", errs(at=1, precision="33ms"))
        self.assertIn("bad condition", errs(when=["cost>=1"]))
        self.assertIn("later step", errs(on_fail={"goto": "x"}))
        self.assertIn("earlier step", errs(after=["x", 1]))
        with self.assertRaises(ChartError):
            load_chart({"format": "chart/1", "steps": []})

    def test_chart_module_is_pure(self) -> None:
        code = ("import sys; sys.path.insert(0, sys.argv[1]); before = set(sys.modules); import chart; "
                "print([m for m in ('numpy', 'cv2', 'time', 'ak_backend', 'step_ctrl') if m in set(sys.modules) - before])")
        out = subprocess.run([sys.executable, "-c", code, str(SAMPLE.parents[1])], capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout.strip(), "[]")


# ----------------------------------------------------------------------------- timing


class TestTiming(unittest.TestCase):
    def test_method_by_precision(self) -> None:
        def stops_with(tol: float, remaining: float, err: float = 0.0) -> str:
            m, run = choose_method(remaining, tol, err)
            while remaining - run - m.lead > 0.01 and m is not METHODS[-1]:  # pretend every stop is on time
                remaining -= run + m.lead
                m, run = choose_method(remaining, tol, err)
            return m.name

        self.assertEqual([stops_with(t, 900) for t in (30, 10, 3, 1)], ["fast", "fast", "slow", "frame"])
        self.assertEqual(stops_with(10, 900, err=5), "normal")  # a worse clock needs a finer method

    def test_method_by_remaining_time(self) -> None:
        self.assertEqual([choose_method(r, 1)[0].name for r in (900, 20, 8, 2)], ["fast", "normal", "slow", "frame"])

    def test_profile_override(self) -> None:
        m = methods_from_profile({"chart_timing": {"slow": {"jitter": 0.2}}})
        self.assertEqual(choose_method(8, 1, methods=m)[0].name, "slow")
        with self.assertRaises(ValueError):
            methods_from_profile({"chart_timing": {"slwo": {}}})

    def test_judge(self) -> None:
        def at(frames: float, err: float = 0.0) -> str:
            return judge_time(10.0, 1, Observation(time=10 + frames / 30, time_err=err / 30))

        self.assertEqual([at(f) for f in (-2, -1, 0, 1, 2)], ["early", "hit", "hit", "hit", "missed"])
        self.assertEqual([at(0, 1.5), at(1, 0.5), at(3, 1.5)], ["indeterminate", "indeterminate", "missed"])
        self.assertEqual(judge_time(10.0, 1, Observation()), "indeterminate")

    @staticmethod
    def drive(clock: BattleClock, seconds: float, speed: str = "1x", recovery: float = 1.0, bar0: float = 0.0,
              now: float = 0.0, step: float = 0.03) -> tuple[float, float]:
        """Run the battle; returns (real time, bar frames) at the end."""
        for _ in range(round(seconds / step)):
            now += step
            bar0 += step * 30 * recovery * {"1x": 1, "2x": 2, "slow": 0.2, "paused": 0}[speed]
            clock.update(now, {"scene": "battle_paused" if speed == "paused" else "battle_running",
                               "speed": "1x" if speed == "paused" else speed, "bar_width": int(bar0 + 1e-6) % 30 * 5})
        return now, bar0

    def test_run_clock_follows_speed(self) -> None:
        c, now, bar = BattleClock(), 0.0, 0.0
        for seconds, speed in ((3, "1x"), (9, "paused"), (3, "2x"), (3, "slow"), (5, "paused"), (6, "1x")):
            now, bar = self.drive(c, seconds, speed, now=now, bar0=bar)
        t, err = c.read()
        self.assertAlmostEqual(t, 3 + 6 + 0.6 + 6, delta=0.12)
        self.assertGreaterEqual(err, abs(t - 15.6))

    def test_bar_gives_the_frame_at_normal_recovery(self) -> None:
        c = BattleClock(12.4, 0.5, BarClock(5, frame_exact=True))
        now, bar = self.drive(c, 5, bar0=369)  # really 12.3
        self.assertEqual(c.read(), (int(bar + 1e-6) / 30, 0.0))
        c.update(now, {"scene": "battle_paused", "speed": "1x", "bar_width": None})
        self.assertGreaterEqual(c.read()[0], bar / 30 - 0.1)  # an unreadable bar does not stop the clock

    def test_changed_recovery_does_not_pull_the_clock(self) -> None:
        for recovery in (0.25, 0.5, 1.1, 1.15):
            c = BattleClock(bar=BarClock(5, frame_exact=True))
            now, bar = self.drive(c, 20)
            self.drive(c, 60, recovery=recovery, now=now, bar0=bar)
            self.assertTrue(c.bar.broken, recovery)
            t, err = c.read()
            self.assertAlmostEqual(t, 80, delta=0.25, msg=str(recovery))
            c = BattleClock(bar=BarClock(5))
            self.drive(c, 60, recovery=recovery)
            self.assertAlmostEqual(c.read()[0], 60, delta=0.3, msg=str(recovery))

    def test_hidden_screen_loses_the_clock(self) -> None:
        c = BattleClock()
        now, _ = self.drive(c, 5)
        for i in range(1, 60):
            c.update(now + i * 0.03, {"scene": "other"})
            if i == 20:
                self.assertAlmostEqual(c.read()[0], 5.6, delta=0.1)  # a short flash is bridged
        self.assertIsNone(c.read()[0])

    @staticmethod
    def marks(*times: float, use: bool = True) -> SpawnMarks:
        return SpawnMarks({"boxes": {"gate": {"box": [0, 0, 20, 20]}}, "events": [{"box": "gate", "t": t, "use": use} for t in times]},
                          backgrounds={"gate": np.zeros((10, 10), np.uint8)})

    def watch(self, clock: BattleClock, seconds: float, spawns: tuple[float, ...], ahead: float = 0.0) -> None:
        """The clock starts `ahead` seconds ahead of the battle; an enemy stays 1 s on the tile."""
        for i in range(round(seconds * 30)):
            t = i / 30
            loud = any(s <= t < s + 1 for s in spawns)
            clock.update(t, {"scene": "battle_running", "speed": "1x"}, {"gate": 30.0 if loud else 3.0})

    def test_mark_sets_the_clock_right(self) -> None:
        for wrong in (-0.6, 0.4, 0.7):
            c = BattleClock(5 + wrong, 0.8, marks=self.marks(9.0, 20.0))
            self.watch(c, 6, (4.0,))  # it appears at 9.0
            t, err = c.read()
            self.assertAlmostEqual(t, 5 + 6 - 1 / 30, delta=0.05)
            self.assertLess(err, 0.12)
            self.assertEqual(len(c.fixes), 1)

    def test_doubtful_marks_are_ignored(self) -> None:
        near = BattleClock(5.4, 0.8, marks=self.marks(9.0, 10.2))  # which of the two?
        self.watch(near, 6, (4.0,))
        early = BattleClock(5, 0.3, marks=self.marks(9.0))  # an effect, far from any mark
        self.watch(early, 3, (2.0,))
        unused = BattleClock(5, 0.3, marks=self.marks(9.0, use=False))
        self.watch(unused, 6, (4.0,))
        for c in (near, early, unused):
            self.assertEqual(c.fixes, [])
            self.assertFalse(c.lost)

    def test_missing_enemies_stop_the_clock(self) -> None:
        c = BattleClock(marks=self.marks(5.0, 9.0, 30.0))
        self.watch(c, 8, ())
        self.assertFalse(c.lost)
        c = BattleClock(marks=self.marks(5.0, 9.0, 30.0))
        self.watch(c, 12, ())
        self.assertTrue(c.lost)
        self.assertIsNone(c.read()[0])

    def test_learning_keeps_common_appearances(self) -> None:
        def seen(spawns: tuple[float, ...], drift: float) -> list[float]:
            return appearances([(i / 30 * (1 + drift), 30.0 if any(s <= i / 30 < s + 1 for s in spawns) else 3.0) for i in range(3600)])

        marks = common_marks([seen((10, 40, 70, 100), 0), seen((10, 40, 73, 100), 0.004), seen((10, 40, 71, 100), 0.002)])
        self.assertEqual([m["use"] for m in marks], [True, True, False, True])
        self.assertAlmostEqual(marks[0]["t"], 10, delta=0.05)
        self.assertEqual([m["use"] for m in common_marks([[10.0, 20.0]])], [False, False])  # one recording proves nothing


# ----------------------------------------------------------------------------- running a chart


class TestRun(unittest.TestCase):
    def test_sample_on_device_and_simulator(self) -> None:
        want = [("deploy", "A", ((2, 1), "right")), ("skill", "A", None), ("retreat", "A", None)]
        game = FakeGame()
        res = run_chart(sample(), device(game))
        self.assertEqual(res["status"], "done", res)
        self.assertEqual(game.actions(), want)  # 14 - 10 = 4 DP at 6 s: B is passed over
        self.assertEqual({s["id"]: s["result"] for s in res["steps"]}["b_in"], SKIPPED)

        sim = SimOps(fake_simulate, sample())
        res2 = run_chart(sample(), sim)
        self.assertEqual(res2["status"], "done", res2)
        self.assertEqual([(e["op"], e["name"]) for e in sim.plan["events"]], [a[:2] for a in want])
        self.assertEqual([(s["id"], s["result"]) for s in res["steps"]], [(s["id"], s["result"]) for s in res2["steps"]])
        self.assertEqual(sim.plan["events"][0]["pos"], [2, 1])
        self.assertAlmostEqual(sim.plan["events"][-1]["t"], 20.2)

    def test_dp_branch(self) -> None:
        for start, taken in ((18, False), (19, True)):  # 14 or 15 DP at 6 s after A
            game = FakeGame(start_dp=start)
            run_chart(sample(), device(game))
            sim = SimOps(lambda *a, **k: fake_simulate(*a, **k, start_dp=start), sample())
            run_chart(sample(), sim)
            self.assertEqual(("deploy", "B", ((3, 2), "down")) in game.actions(), taken)
            self.assertEqual([a[:2] for a in game.done], [(e["op"], e["name"]) for e in sim.plan["events"]])

    def test_resolution_and_hand_order(self) -> None:
        seen = []
        for size, hand in (((1600, 900), "ABC"), ((1280, 720), "CBA"), ((2560, 1440), "BAC")):
            game = FakeGame(size=size, hand=hand, start_dp=19)
            self.assertEqual(run_chart(sample(), device(game))["status"], "done")
            seen.append(game.actions())
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])

    def retreat_at(self, precision: str | None, game: FakeGame, at: float = 20.0, **kw: Any) -> dict[str, Any]:
        step = {"id": "out", "at": at, "op": "retreat", "name": "A", **({"precision": precision} if precision else {})}
        c = chart_of({"id": "in", "op": "deploy", "name": "A", "pos": [2, 1], "facing": "up"}, step)
        return run_chart(c, kw["ops"] if "ops" in kw else device(game, **kw))

    def test_precision_on_device(self) -> None:
        last = {}
        for precision, tol in ((None, None), ("30F", 30), ("10F", 10), ("3F", 3), ("1F", 1)):
            for tap_ms in (30.0, 40.0, 55.0):
                game = FakeGame(start_dp=20, tap_ms=tap_ms)
                row = self.retreat_at(precision, game)["steps"][-1]
                self.assertEqual(row["result"], OK, (precision, tap_ms, row))
                self.assertTrue(all(game.paused_inputs))
                frame = game.done[-1][3]
                self.assertAlmostEqual(row["time"] * 30, frame, places=1)  # the log tells the true frame
                self.assertAlmostEqual(row["error_frames"], frame - 600, places=1)
                if tol is not None:
                    self.assertLessEqual(abs(frame - 600), tol)
            last[precision] = row["methods"]
        self.assertEqual(last[None], ["normal"])
        self.assertEqual(last["30F"], ["fast"])
        self.assertEqual(last["3F"][-1], "slow")
        self.assertEqual(last["1F"], ["fast", "normal", "slow", "frame"])

    def test_overshoot_is_a_miss(self) -> None:
        # The timing table claims a perfect stop at 2x, the game needs several frames: 1F cannot be met.
        game = FakeGame(start_dp=20)
        c = chart_of({"id": "in", "op": "deploy", "name": "A", "pos": [2, 1], "facing": "up"},
                     {"id": "out", "at": 20, "precision": "1F", "op": "retreat", "name": "A"})
        res = run_chart(c, device(game), methods=(Method("normal", 0, 0), Method("fast", 0, 0)))
        self.assertEqual(res["steps"][-1]["result"], MISSED, res)
        self.assertFalse(res["steps"][-1]["performed"])
        self.assertEqual(res["status"], "stopped")
        self.assertIn("A", game.units)

    def test_coarse_clock_is_indeterminate(self) -> None:
        game = FakeGame(start_dp=20)
        ops = device(game)
        ops.clock = BattleClock(bar=BarClock(5, px_err=5))  # +-1.5F
        c = chart_of({"id": "in", "op": "deploy", "name": "A", "pos": [2, 1], "facing": "up"},
                     {"id": "out", "at": 5, "precision": "1F", "op": "retreat", "name": "A"})
        res = run_chart(c, ops)
        self.assertEqual(res["steps"][-1]["result"], INDETERMINATE, res)
        self.assertIn("A", game.units)

    def test_without_the_bar_1f_is_indeterminate(self) -> None:
        game = FakeGame(start_dp=20)
        ops = device(game)
        c = chart_of({"id": "in", "op": "deploy", "name": "A", "pos": [2, 1], "facing": "up"},
                     {"id": "out", "at": 5, "precision": "1F", "op": "retreat", "name": "A"})
        game.hide_bar = True
        self.assertEqual(run_chart(c, ops)["steps"][-1]["result"], INDETERMINATE)

    def test_other_recovery_speed(self) -> None:
        # -75% and +15% (bar runs at another speed): the bar must not be believed, 10F still works.
        for recovery in (0.25, 1.15):
            game = FakeGame(start_dp=20)
            game.recovery = recovery
            row = self.retreat_at("10F", game)["steps"][-1]
            self.assertEqual(row["result"], OK, row)
            self.assertLessEqual(abs(game.done[-1][3] - 600), 10)
            self.assertLessEqual(abs(row["error_frames"] - (game.done[-1][3] - 600)), row["error_uncertainty_frames"] + 0.5)

    def test_known_recovery_speed(self) -> None:
        """Contract, a unit that speeds it up, and cost below zero for a while: the bar still counts the frames."""
        for recovery, boost, debt, precision, tol in (
                (0.25, 1.0, False, "3F", 3), (0.25, 1.0, True, "6F", 6), (1.0, 1.0, True, "3F", 3), (1.0, 1.1, False, "1F", 1), (0.5, 1.15, False, "3F", 3)):
            for tap_ms in (30.0, 40.0, 55.0):
                game = FakeGame(start_dp=20, tap_ms=tap_ms)
                game.recovery, game.boost = recovery, {"A": boost}
                if debt:
                    game.debt = lambda f: 200 <= f < 290 or 400 <= f < 450
                ops = device(game)
                ops.board.unit_recovery = {"A": boost}
                assert ops.clock.bar is not None
                ops.clock.bar.recovery = recovery
                row = self.retreat_at(precision, game, ops=ops)["steps"][-1]
                at = (recovery, boost, debt, tap_ms, row)
                self.assertFalse(ops.clock.bar.broken, at)
                self.assertEqual(row["result"], OK, at)
                off = game.done[-1][3] - 600
                self.assertLessEqual(abs(off), tol, at)
                self.assertLessEqual(abs(row["error_frames"] - off), row["error_uncertainty_frames"] + 0.5, at)

    def test_unknown_unit_speed_is_noticed(self) -> None:
        for boost in (1.1, 1.15):
            game = FakeGame(start_dp=20)
            game.boost = {"A": boost}
            ops = device(game)
            row = self.retreat_at("1F", game, ops=ops)["steps"][-1]
            self.assertTrue(ops.clock.bar.broken)  # type: ignore[union-attr]
            self.assertEqual(row["result"], INDETERMINATE, row)

    def test_after_counts_from_the_action(self) -> None:
        """The battle time is unknown by half a second; the time since the last action is exact."""
        good = 0
        for first in ("24", "26"):
            for delay in range(80, 110, 6):
                game = FakeGame(start_dp=20)
                c = chart_of({"id": "in", "at": int(first) / 5, "op": "deploy", "name": "A", "pos": [2, 1], "facing": "up"},
                             {"id": "out", "after": ["in", f"{delay}F"], "precision": "1F", "op": "retreat", "name": "A"})
                row = run_chart(c, device(game, start_time=0.3))["steps"][-1]
                if row["result"] == OK:
                    good += 1
                    self.assertEqual(row["since"], "in")
                    self.assertLessEqual(abs(game.done[1][3] - game.done[0][3] - delay), 1, row)
                else:
                    self.assertEqual(row["result"], INDETERMINATE, row)
        self.assertGreaterEqual(good, 8)  # the first two frames of a second cannot be told apart

    @staticmethod
    def with_enemy(game: FakeGame, really: float, marked: float | None = None, bar: bool = True) -> DeviceOps:
        """An enemy appears at `really` seconds; the marks file says `marked`."""

        class Watched(SpawnMarks):
            def energies(self, _frame: Any) -> dict[str, float]:
                return {"gate": 30.0 if really * 30 <= game.frames < really * 30 + 30 else 3.0}

        marks = Watched({"boxes": {"gate": {"box": [0, 0, 20, 20]}},
                         "events": [{"box": "gate", "t": really if marked is None else marked, "name": "bird"}]},
                        backgrounds={"gate": np.zeros((10, 10), np.uint8)})
        ops = device(game, marks=marks)
        if not bar:
            ops.clock.bar = None
        return ops

    def out_after(self, delay: Any, precision: str | None = None) -> Any:
        return chart_of({"id": "in", "op": "deploy", "name": "A", "pos": [2, 1], "facing": "up"},
                        {"id": "out", "after_enemy": ["bird", delay], "op": "retreat", "name": "A",
                         **({"precision": precision} if precision else {})})

    def test_after_enemy(self) -> None:
        for bar in (True, False):
            for precision, tol in ((None, None), ("10F", 10), ("6F", 6), ("3F", 3)):
                for tap_ms in (30.0, 40.0, 55.0):
                    game = FakeGame(start_dp=20, tap_ms=tap_ms)
                    res = run_chart(self.out_after("60F", precision), self.with_enemy(game, 9.0, bar=bar))
                    row = res["steps"][-1]
                    at = (bar, precision, tap_ms, row)
                    self.assertEqual((row.get("since"), row["target"]), ("bird", 2.0), at)
                    if row["result"] == INDETERMINATE and not bar and tol in (3, 6):
                        self.assertIn("A", game.units)  # honest: too coarse without the bar, and not carried out
                        continue
                    self.assertEqual(row["result"], OK, at)
                    off = game.done[-1][3] - 330
                    self.assertLessEqual(abs(off), tol or 12, at)
                    self.assertLessEqual(abs(row["error_frames"] - off), row["error_uncertainty_frames"] + 1, at)

    def test_after_enemy_does_not_need_the_battle_time(self) -> None:
        # The battle clock is 0.4 s off and the bar useless: the delay still counts from the appearance.
        game = FakeGame(start_dp=20)
        ops = self.with_enemy(game, 9.0, marked=9.4, bar=False)
        ops.clock.start_err = ops.clock._base = 0.5
        self.assertEqual(run_chart(self.out_after(2, "10F"), ops)["steps"][-1]["result"], OK)
        self.assertLessEqual(abs(game.done[-1][3] - 330), 10)

    def test_enemy_that_never_comes(self) -> None:
        game = FakeGame(start_dp=20)
        res = run_chart(self.out_after(1), self.with_enemy(game, 99.0, marked=5.0))
        self.assertEqual((res["status"], res["steps"][-1]["result"]), ("stopped", INDETERMINATE), res)
        self.assertIn("not seen", res["reason"])
        self.assertIn("A", game.units)
        self.assertFalse(game.running)

    def test_after_enemy_in_the_simulator(self) -> None:
        for delay in ("60F", 2):
            c = self.out_after(delay, "1F")
            with self.assertRaises(ValueError):
                SimOps(fake_simulate, c)
            ops = SimOps(lambda p, **kw: fake_simulate(p, start_dp=20, **kw), c, appear={"bird": 9.0})
            res = run_chart(c, ops)
            self.assertEqual(res["status"], "done", res)
            self.assertAlmostEqual(ops.plan["events"][-1]["t"], 11.0, delta=1 / 30 + 1e-6)

    def test_missing_mark_is_reported(self) -> None:
        self.assertEqual(missing_marks(self.out_after(1), None), ["bird"])
        ops = device(FakeGame())
        self.assertIn("no mark named bird (--marks)", rehearse(self.out_after(1), ops)["problems"])

    def test_two_actions_in_one_pause(self) -> None:
        game = FakeGame(start_dp=40)
        c = chart_of({"id": "a", "at": 3, "op": "deploy", "name": "A", "pos": [2, 1], "facing": "up"},
                     {"id": "b", "op": "deploy", "name": "B", "pos": [4, 3], "facing": "left"})
        self.assertEqual(run_chart(c, device(game))["status"], "done")
        self.assertEqual(game.done[0][3], game.done[1][3])

    def test_failed_input_stops(self) -> None:
        game = FakeGame(start_dp=20)
        game.ignore_drags = True
        res = self.retreat_at(None, game)
        self.assertEqual((res["status"], len(res["steps"]), res["steps"][0]["result"]), ("stopped", 1, FAILED))
        self.assertIn("nothing changed", res["reason"])
        self.assertFalse(game.running)

    def test_lost_pause_taps(self) -> None:
        for lost in (1, 2, 3, 4):
            game = FakeGame(start_dp=20)
            game.lose_taps = [lost]
            res = self.retreat_at("10F", game)
            self.assertFalse(game.running, lost)
            row = res["steps"][-1]
            # Either still inside the window or reported as not; never a wrong "ok".
            self.assertEqual(row["result"] == OK, bool(game.done[-1][0] == "retreat" and abs(game.done[-1][3] - 600) <= 10), res)

    def test_missing_card(self) -> None:
        c = chart_of({"id": "z", "op": "deploy", "name": "Z", "pos": [2, 1]})
        self.assertIn("no card of Z", run_chart(c, device(FakeGame()))["reason"])

    def test_timeout(self) -> None:
        game = FakeGame()
        c = chart_of({"id": "k", "when": ["killed>=5"], "op": "skill", "name": "A"})
        res = run_chart(c, device(game), timeout_s=3)
        self.assertIn("timed out waiting for killed>=5", res["reason"])
        self.assertFalse(game.running)

    def test_rehearsal_never_touches(self) -> None:
        game = FakeGame()
        res = rehearse(sample(), device(game))
        self.assertEqual((res["problems"], res["not_in_hand"], game.done, game.pause_taps, game.selected), ([], [], [], 0, None))

    def test_simulator_error_is_a_failure(self) -> None:
        c = chart_of({"id": "a", "op": "deploy", "name": "A", "pos": [2, 1]})
        sim = SimOps(fake_simulate, c)
        res = run_chart(c, sim)
        self.assertEqual((res["steps"][0]["result"], sim.plan["events"]), (FAILED, []))


class FakeScenes(Scenes):
    """Knows the game's frame; `zero` is the frame of the moment, templates cover first..last."""

    def __init__(self, game: FakeGame, zero: int, first: int = -12, last: int = 3, select: Any = None) -> None:
        super().__init__({"s": Scene([0, 0, 2, 2], first, [1.0] * (last - first + 1), np.zeros((last - first + 1, 2, 2)), select)})
        self.game, self.zero = game, zero
        self.blind: Any = lambda n: False
        self.lie: dict[int, int] = {}

    def match(self, name: str, frame_rgb: np.ndarray) -> int | None:
        n = self.game.frame - self.zero
        assert not self.game.running and self.game.selected
        lo, hi = self.span(name)
        return None if not lo <= n <= hi or self.blind(n) else self.lie.get(n, n)


class TestScene(unittest.TestCase):
    A = {"id": "a", "after_match": ["s", 0], "around": 10, "op": "deploy", "name": "A", "pos": [1, 1], "facing": "right"}

    def play(self, *steps: dict[str, Any], zero: int = 300, tap_ms: float = 20.0, setup: Any = None, **kw: Any) -> tuple[FakeGame, dict[str, Any]]:
        game = FakeGame(start_dp=20, tap_ms=tap_ms)
        sc = FakeScenes(game, zero, **kw)
        if setup:
            setup(game, sc)
        return game, run_chart(chart_of(*(steps or (self.A,))), device(game, scenes=sc))

    def test_acts_on_the_very_frame(self) -> None:
        for zero in (290, 300, 304):  # `around` is only roughly right
            for step, off in ((self.A, 0), ({**self.A, "after_match": ["s", "3F"]}, 3)):
                game, res = self.play(step, zero=zero)
                self.assertEqual((res["status"], game.done[0][3]), ("done", zero + off), res)
                self.assertEqual(res["steps"][0]["error_frames"], 0)
                self.assertTrue(all(game.paused_inputs))

    def test_does_not_need_the_bar(self) -> None:
        def hide(game: FakeGame, _: Any) -> None:
            game.hide_bar = True

        game, res = self.play(setup=hide)
        self.assertEqual((res["status"], game.done[0][3]), ("done", 300), res)

    def test_retreat_and_skill_with_the_unit_selected(self) -> None:
        for op, at in (("retreat", 300), ("skill", 500)):
            game, res = self.play({"id": "d", "op": "deploy", "name": "A", "pos": [1, 1], "facing": "right"},
                                  {"id": "x", "after_match": ["s", 0], "around": at / 30, "op": op, "name": "A"}, zero=at)
            self.assertEqual((res["status"], game.done[-1][0], game.done[-1][3]), ("done", op, at), res)

    def test_unknown_picture_is_not_acted_on(self) -> None:
        for zero, reason in ((400, "not recognised"), (300, "lost")):
            def blind(_: FakeGame, sc: FakeScenes, zero: int = zero) -> None:
                sc.blind = lambda n: zero == 300 and n >= -3

            game, res = self.play(zero=zero, setup=blind)
            self.assertEqual((game.done, res["steps"][0]["result"]), ([], INDETERMINATE), res)
            self.assertIn(reason, res["steps"][0]["reason"])

    def test_target_hidden_for_a_frame(self) -> None:
        def blind(_: FakeGame, sc: FakeScenes) -> None:
            sc.blind = lambda n: n == 0

        game, res = self.play(setup=blind)
        self.assertEqual((game.done, res["steps"][0]["result"]), ([], MISSED), res)
        game, res = self.play({**self.A, "precision": "1F"}, setup=blind)
        self.assertEqual((res["status"], game.done[0][3]), ("done", 301), res)

    def test_look_alike_is_ignored(self) -> None:
        def lie(_: FakeGame, sc: FakeScenes) -> None:
            sc.lie = {-9: 0}

        game, res = self.play(setup=lie)
        self.assertEqual((res["status"], game.done[0][3]), ("done", 300), res)

    def test_condition_that_never_holds(self) -> None:
        game, res = self.play({**self.A, "when": ["dp>=90"]})
        self.assertEqual((game.done, res["steps"][0]["result"]), ([], MISSED), res)

    def test_too_late(self) -> None:
        game, res = self.play({"id": "w", "at": 12, "op": "wait"}, self.A)
        self.assertEqual((game.done, res["steps"][-1]["result"]), ([], MISSED), res)

    def test_simulator(self) -> None:
        chart = chart_of({**self.A, "after_match": ["s", "2F"]})
        ops = SimOps(lambda *a, **k: fake_simulate(*a, **k, start_dp=20), chart, matches={"s": 5.0})
        self.assertEqual(run_chart(chart, ops)["status"], "done")
        self.assertAlmostEqual(ops.plan["events"][0]["t"], 5 + 2 / 30, places=5)
        with self.assertRaises(ValueError):
            SimOps(fake_simulate, chart)

    def test_validation(self) -> None:
        def errs(**kw: Any) -> list[str]:
            return validate({"format": "chart/1", "steps": [{**self.A, **kw}]})

        self.assertEqual(errs(), [])
        self.assertEqual(errs(precision="2F"), [])
        self.assertTrue(errs(at=3) and errs(around="x") and errs(after_match=["s", -1]))
        no_around = {k: v for k, v in self.A.items() if k != "around"}
        self.assertTrue(validate({"format": "chart/1", "steps": [no_around]}))
        self.assertTrue(validate({"format": "chart/1", "steps": [{"id": "w", "op": "wait", "after_match": ["s", 0], "around": 3}]}))

    def test_problems_before_the_start(self) -> None:
        sc = FakeScenes(FakeGame(), 0, select={"unit": "B"})
        self.assertIn("no scene", scene_problems(chart_of(self.A), None)[0])
        self.assertIn("another selection", scene_problems(chart_of(self.A), sc)[0])
        self.assertIn("-12..3", scene_problems(chart_of({**self.A, "after_match": ["s", "9F"]}), sc)[0])

    def test_recording(self) -> None:
        import tempfile

        game = FakeGame(start_dp=20, tap_ms=20.0)
        with tempfile.TemporaryDirectory() as d:
            res = run_chart(chart_of(self.A), device(game, record_to=d), record=260)
            greys, meta = load_run(d)
        self.assertEqual((res["status"], game.done, len(greys), len(meta["times"])), ("stopped", [], 261, 261))
        self.assertEqual(meta["select"], {"card": True})
        self.assertTrue(meta["times"][0] < 10 < meta["times"][-1] and not game.running)

    @staticmethod
    def film(first: float, steps: int, seed: int, walk: float = 1.5, skip: int | None = None) -> np.ndarray:
        """A walking blob in small steps: the picture changes once per game frame, with a little noise."""
        noise, back = np.random.default_rng(seed), np.random.default_rng(1).integers(30, 60, (900, 1600)).astype(np.float32)
        yy, xx = np.mgrid[0:200, 0:800]  # the rest of the picture stands still
        out = []
        for i in range(steps):
            n = int(first + i * 0.1 + 1e-6)
            n += skip is not None and n >= skip
            blob = 150 * np.exp(-(((xx - 200 - walk * 4 * n) / 25) ** 2 + ((yy - 100) / 25) ** 2))
            img = back.copy()
            img[200:400, 100:900] += blob + noise.normal(0, 0.4, blob.shape)
            out.append(np.clip(img, 0, 255).astype(np.uint8))
        return np.stack(out)

    def test_templates_from_two_battles(self) -> None:
        import tempfile

        one, two = self.film(3, 90, 2), self.film(4.5, 60, 3)
        meta = {"times": [i / 300 for i in range(90)], "around": 0.105, "select": {"card": True}}
        scene, report = build(one, meta, [two])
        self.assertEqual((report["zero"], scene.first, scene.last), (32, -3, 5), report)
        self.assertEqual(check_run(scene, two)["frames"], 7)
        self.assertEqual([scene.match(f) for f in two], [int(4.5 + i * 0.1 + 1e-6) - 6 for i in range(60)])
        self.assertIsNone(scene.match(self.film(14, 1, 4)[0]))
        with tempfile.TemporaryDirectory() as d:
            save_scene(Path(d) / "x.json", "s", scene)
            back = load_scenes(Path(d) / "x.json")
            rgb = np.repeat(two[0][..., None], 3, axis=2)
            self.assertEqual((back.span("s"), back.select("s"), back.match("s", rgb)), ((-3, 5), {"card": True}, -2))

    def test_unusable_recordings(self) -> None:
        box = np.s_[:, 200:400, 200:600]
        self.assertEqual(split_frames(self.film(0, 60, 2, walk=0.0)[box].astype(np.float32), 30), [])  # nothing moves
        doubled = self.film(0, 100, 2)[box].astype(np.float32)
        doubled[70:80] = doubled[65]  # a frame that looks like the one before
        for groups in split_frames(doubled, 30):
            self.assertLessEqual(groups[-1][-1], 59)
        self.assertEqual(split_frames(doubled, 65), [])
        stops = np.concatenate([self.film(0, 60, 2), np.repeat(self.film(6, 1, 3), 40, axis=0)])
        scene, _ = build(stops, {"times": [i / 300 for i in range(100)], "around": 0.1})
        self.assertLessEqual(scene.last, 2)  # not the picture of standing still
        self.assertIsNone(scene.match(stops[-1]))


class TestScreen(unittest.TestCase):
    def test_saved_frames(self) -> None:
        cfg = {"profile": json.loads((SAMPLE.parents[2] / "knowledge/profiles/mumu-cn.json").read_text(encoding="utf-8"))}
        read = screen_reader(cfg, None)
        # d4: dimmed, waiting for the facing. n36: bright map beside the bar, blue tiles where the panel would be.
        for name, width, panel in (("d4", 138, True), ("m10", 83, False), ("n36", 97, False), ("r20", 134, False)):
            bgr = read_image(SAMPLE.parent / "state" / f"{name}.jpg")
            for size in ((1600, 900), (1280, 720)):
                st = read(cv2.resize(bgr, size, interpolation=cv2.INTER_AREA)[:, :, ::-1].copy(), False)
                self.assertAlmostEqual(st["bar_width"], width, delta=2, msg=(name, size))
                self.assertEqual((st["panel_open"], st["skill_ready"]), (panel, False), (name, size))

    def test_ready_plate_is_found(self) -> None:
        cfg = {"profile": json.loads((SAMPLE.parents[2] / "knowledge/profiles/mumu-cn.json").read_text(encoding="utf-8"))}
        st = screen_reader(cfg, None)(read_image(SAMPLE.parent / "state" / "ready_bd1.jpg")[:, :, ::-1].copy(), False)
        self.assertTrue(st["panel_open"] and st["skill_ready"])
        self.assertAlmostEqual(st["skill_btn"][0] * 1600, 1088, delta=12)
        self.assertAlmostEqual(st["skill_btn"][1] * 900, 512, delta=12)

    def test_uncalibrated_clock_does_not_promise_1f(self) -> None:
        self.assertGreater(BarClock(5).err, 0.5)


class TestBoard(unittest.TestCase):
    def test_exact_tile_wins(self) -> None:
        tiles = [[0, 0], [7, 0], [7, 4], [0, 4]]
        view = {"tiles": tiles, "px": [project(*t, False) for t in tiles]}
        b = Board({"ref_size": [1600, 900], "views": {"normal": view, "tilted": {**view, "exact": {"3,2": [800, 450]}}}})
        x, y = b.locate([3, 2], "normal")
        self.assertAlmostEqual(x * 1600, project(3, 2, False)[0], places=3)
        self.assertAlmostEqual(y * 900, project(3, 2, False)[1], places=3)
        self.assertEqual(b.locate([3, 2], "tilted"), (0.5, 0.5))


if __name__ == "__main__":
    unittest.main()
