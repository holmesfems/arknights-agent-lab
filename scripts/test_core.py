"""Unit tests for offline logic in scripts/ (no live game window required)."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

import cv2
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cv_files import read_image
from ak_backend import GameBackend, crop_relative
from ak_mumu import decode_rgba_framebuffer
from ak_recorder import record_loop
from ak_window import interpolate_points, rel_box_to_screen, rel_to_screen
from cost_bar import compute_tick_delta, estimate_px_per_tick, measure_cost_bar_array
from fk_video import build_ticks_from_bar_widths, cmd_frame, cmd_sheet, cmd_timeline
from state_detect import detect_state
from step_ctrl import (
    DEFAULT_BUTTONS,
    ObsOptions,
    TickCounter,
    capture_bundle,
    parse_condition,
    read_bar,
    resolve_config,
    run_batch_ops,
    run_wait_until,
)

TESTDATA = SCRIPTS_DIR / "testdata" / "state"
MUMU_PROFILE = SCRIPTS_DIR.parent / "knowledge" / "profiles" / "mumu-cn.json"


class TestCoordinateHelpers(unittest.TestCase):
    def test_rel_to_screen_and_box(self) -> None:
        rect = [100, 50, 1100, 650]  # 1000 x 600
        self.assertEqual(rel_to_screen(rect, 0.5, 0.25), (600, 200))
        self.assertEqual(rel_box_to_screen(rect, [0.1, 0.2, 0.9, 0.8]), (200, 170, 1000, 530))

    def test_interpolate_points(self) -> None:
        pts = interpolate_points(0, 100, 100, 200, steps=4)
        self.assertEqual(pts, [(25, 125), (50, 150), (75, 175), (100, 200)])

    def test_decode_rgba_framebuffer_and_crop(self) -> None:
        # 2x2 RGBA where bottom row (row 1 in raw OpenGL order) is red and top row (row 0) is blue
        raw = np.zeros((2, 2, 4), dtype=np.uint8)
        raw[0, :, :] = [0, 0, 255, 255]  # bottom after flip_y=True
        raw[1, :, :] = [255, 0, 0, 255]  # top after flip_y=True
        rgb = decode_rgba_framebuffer(raw.tobytes(), width=2, height=2, flip_y=True, channel_order="RGBA")
        self.assertEqual(rgb[0, 0].tolist(), [255, 0, 0])
        self.assertEqual(rgb[1, 0].tolist(), [0, 0, 255])
        top_half = crop_relative(rgb, [0.0, 0.0, 1.0, 0.5])
        self.assertEqual(top_half.shape, (1, 2, 3))
        self.assertEqual(top_half[0, 0].tolist(), [255, 0, 0])


class TestCostBarMath(unittest.TestCase):
    def test_measure_cost_bar_array(self) -> None:
        img = np.zeros((40, 220, 3), dtype=np.uint8)
        # Draw a bright noise blob on the right (higher x), and the actual cost bar starting at x=12
        img[5:9, 150:190] = 240
        img[22:25, 12:12 + 85] = 250
        res = measure_cost_bar_array(img)
        self.assertIsNotNone(res)
        assert res is not None
        self.assertEqual(res["left"], 12)
        self.assertEqual(res["width"], 85)
        self.assertIn(res["row"], (22, 23, 24))

    def test_measure_ignores_specks_and_slanted_highlights(self) -> None:
        img = np.zeros((40, 220, 3), dtype=np.uint8)
        img[3, 2:4] = 255  # speck left of the bar
        img[5, 2:8] = 255  # one-row glint
        for k in range(12):  # slanted white edge of a map tile
            img[8 + k, 4 + 3 * k : 24 + 3 * k] = 255
        self.assertIsNone(measure_cost_bar_array(img))
        img[30:35, 60:60 + 40] = 250
        self.assertEqual(measure_cost_bar_array(img), {"row": 30, "left": 60, "width": 40})

    def test_estimate_px_per_tick(self) -> None:
        # Simulate 30 phases with 5.0 px per tick starting at 4 px
        widths = [int(round(4 + 5.0 * k)) for k in range(30)]
        est = estimate_px_per_tick(widths)
        self.assertEqual(est["width_min"], 4)
        self.assertEqual(est["width_max"], 149)
        self.assertAlmostEqual(est["px_per_tick_est"], 5.0, places=2)

    def test_compute_tick_delta_normal_and_wrap(self) -> None:
        d1 = compute_tick_delta(before_width=54, after_width=64, px_per_tick=5.0, bar_px_at_phase0=4.0)
        self.assertFalse(d1["wrapped"])
        self.assertAlmostEqual(d1["delta_ticks_est"], 2.0, places=2)

        # Phase 28 (144px) -> Phase 1 (9px) = +3 ticks across wrap
        d2 = compute_tick_delta(before_width=144, after_width=9, px_per_tick=5.0, bar_px_at_phase0=4.0)
        self.assertTrue(d2["wrapped"])
        self.assertAlmostEqual(d2["delta_ticks_est"], 3.0, places=2)


class TestFkVideoPipeline(unittest.TestCase):
    def test_build_ticks_with_pause_and_wrap(self) -> None:
        # 1 full cycle (3 frames per phase) with a 25-frame pause at phase 5, then wrap to phase 2
        phases: list[int] = []
        for p in range(30):
            phases.extend([p] * (25 if p == 5 else 3))
        phases.extend([0, 1, 2])
        widths = np.array([int(round(5 + p * 4.0)) for p in phases])
        ticks, px, e0 = build_ticks_from_bar_widths(widths)
        self.assertAlmostEqual(px, 4.0, places=2)
        self.assertAlmostEqual(e0, 5.0, places=2)
        self.assertEqual(int(ticks[-1]), 32)
        # During the 25-frame pause at phase 5 (indices 15..39), tick must stay constant at 5
        self.assertTrue(np.all(ticks[15:40] == 5))

    def test_end_to_end_synthetic_video(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            video_path = root / "synthetic.mp4"
            out_dir = root / "fk_out"
            sheet_path = root / "sheet_日本語.jpg"
            frame_path = root / "frame_テスト.png"

            W, H = 640, 360
            writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (W, H))
            self.assertTrue(writer.isOpened())

            # Generate 45 ticks (1.5 cost points), 3 video frames per tick so every width appears >= 3 times
            # Bar placed inside detect_bar search region: x in [460..640], y in [245..316]
            bar_x = 490
            bar_y = 290
            for t in range(45):
                phase = t % 30
                width = 4 + phase * 4
                for _rep in range(3):
                    frame = np.zeros((H, W, 3), dtype=np.uint8)
                    frame[bar_y : bar_y + 4, bar_x : bar_x + width] = 245
                    # Simulated enemy counter flash at tick 35
                    if t >= 35:
                        frame[20:45, 300:360] = 220
                    writer.write(frame)
            writer.release()

            class Args:
                pass

            t_args = Args()
            t_args.video = str(video_path)
            t_args.bar = None
            t_args.counter = "300,20,60,25"
            t_args.counter_threshold = 12.0
            t_args.out = str(out_dir)
            cmd_timeline(t_args)

            summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["frames"], 135)
            self.assertAlmostEqual(summary["px_per_tick"], 4.0, delta=0.25)
            self.assertTrue(any(chg[1] == 35 for chg in summary["counter_changes[frame,tick,diff]"]))

            s_args = Args()
            s_args.video = str(video_path)
            s_args.timeline = str(out_dir)
            s_args.ticks = "30:40"
            s_args.crop = "280,10,100,60"
            s_args.extra = ["480,280,150,25"]
            s_args.step = 2
            s_args.width = 160
            s_args.cols = 3
            s_args.out = str(sheet_path)
            cmd_sheet(s_args)
            self.assertTrue(sheet_path.exists())
            self.assertGreater(sheet_path.stat().st_size, 0)

            f_args = Args()
            f_args.video = str(video_path)
            f_args.at = 10
            f_args.crop = None
            f_args.out = str(frame_path)
            cmd_frame(f_args)
            self.assertTrue(frame_path.exists())


class TestRecorder(unittest.TestCase):
    def test_record_loop_offline_synthetic(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_mp4 = Path(td) / "clip.mp4"
            idx = {"n": 0}

            def fake_cap() -> np.ndarray:
                img = np.zeros((180, 320, 3), dtype=np.uint8)
                w = 8 + (idx["n"] % 30) * 2
                img[145:148, 275 : min(318, 275 + w)] = 240
                idx["n"] += 1
                return img

            summary = record_loop(
                capture_fn=fake_cap,
                out_path=out_mp4,
                fps=30.0,
                duration_sec=0.25,
                track_cost_bar=True,
                bar_box_rel=[0.84, 0.78, 0.995, 0.86],
            )
            self.assertTrue(out_mp4.exists())
            self.assertGreater(summary["written"], 2)
            self.assertEqual(summary["dropped"], 0)
            self.assertIsNone(summary["writer_error"])
            self.assertTrue(Path(summary["frames_csv"]).exists())


class _DummyBackend(GameBackend):
    name = "dummy"

    def __init__(self) -> None:
        self.events: list[tuple[str, Any]] = []

    def get_size(self) -> tuple[int, int]:
        return (320, 180)

    def capture_full(self) -> np.ndarray:
        self.events.append(("capture", None))
        return np.zeros((180, 320, 3), dtype=np.uint8)

    def check_rel_point(self, rx: float, ry: float) -> tuple[bool, dict[str, Any]]:
        return True, {"rx": rx, "ry": ry}

    def click_rel(self, rx: float, ry: float, hold_ms: float = 18.0, force: bool = False) -> dict[str, Any]:
        self.events.append(("click", (rx, ry)))
        return {"clicked_rel": [rx, ry]}

    def drag_rel(
        self,
        rx0: float,
        ry0: float,
        rx1: float,
        ry1: float,
        duration_ms: float = 320.0,
        steps: int = 20,
        start_hold_ms: float = 30.0,
        end_hold_ms: float = 40.0,
        force: bool = False,
    ) -> dict[str, Any]:
        self.events.append(("drag", (rx0, ry0, rx1, ry1)))
        return {"dragged_rel": [[rx0, ry0], [rx1, ry1]]}

    def describe(self) -> dict[str, Any]:
        return {"backend": "dummy"}


class TestBatchOps(unittest.TestCase):
    def test_run_batch_ops_sequence(self) -> None:
        be = _DummyBackend()
        cfg = {
            "buttons": dict(DEFAULT_BUTTONS),
            "cost_bar_box_rel": [0.85, 0.79, 0.998, 0.85],
            "px_per_tick": 5.0,
            "bar_px_at_phase0": 0.0,
            "hold_ms": 10.0,
        }
        ops = [
            {"op": "click", "rx": 0.35, "ry": 0.41},
            {"op": "sleep", "ms": 5},
            {"op": "drag", "x0": 0.8, "y0": 0.2, "x1": 0.2, "y1": 0.5, "duration_ms": 10, "steps": 2},
            {"op": "capture", "name": "final"},
        ]
        with tempfile.TemporaryDirectory() as td:
            res = run_batch_ops(be, cfg, ops, save_dir=Path(td), save_full=True)
            self.assertEqual(len(res), 4)
            self.assertEqual([e[0] for e in be.events], ["click", "drag", "capture"])
            self.assertTrue((Path(td) / "final_full.png").exists())


def _read_rgb(path: Path) -> np.ndarray:
    bgr = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


class TestCostBarScreenshots(unittest.TestCase):
    """Real MuMu CN 1600x900 frames read with the shipped profile."""

    def setUp(self) -> None:
        self.cfg = resolve_config(argparse.Namespace(profile=str(MUMU_PROFILE)))

    def test_widths(self) -> None:
        # d4 is the dimmed screen while choosing a direction (bar brightness about 155)
        for name, width in {"m10": 83, "n36": 97, "r20": 134, "d4": 138}.items():
            with self.subTest(name):
                bar = read_bar(_read_rgb(TESTDATA / f"{name}.jpg"), self.cfg)
                self.assertIsNotNone(bar)
                self.assertAlmostEqual(bar["width"], width, delta=2)
                self.assertLessEqual(bar["left"], 1)

    def test_result_screen_is_not_a_bar(self) -> None:
        self.assertIsNone(read_bar(_read_rgb(TESTDATA / "end.jpg"), self.cfg))

    def test_empty_track_is_not_a_bar(self) -> None:
        for name in ("m10", "n36", "r20", "d4"):
            with self.subTest(name):
                img = _read_rgb(TESTDATA / f"{name}.jpg")
                img[670:685, 1449:1590] = img[670:685, 1591:1592]  # paint the unfilled track over the bar
                self.assertIsNone(read_bar(img, self.cfg))


class TestStateDetect(unittest.TestCase):
    """Representative MuMu CN 1600x900 screenshots (2026-12) -> numbers."""

    def test_paused_1x(self) -> None:
        s = detect_state(_read_rgb(TESTDATA / "m10.jpg"))
        self.assertEqual(s["scene"], "battle_paused")
        self.assertEqual(s["speed"], "1x")
        self.assertEqual(s["cost"], 30)
        self.assertEqual(s["enemies"], [0, 65])
        self.assertEqual(s["life"], 3)
        self.assertEqual(s["deploy_left"], 8)
        self.assertEqual(len(s["cards"]), 12)
        self.assertTrue(all(c["ready"] for c in s["cards"]))  # cost 30 >= every card

    def test_running_low_cost(self) -> None:
        s = detect_state(_read_rgb(TESTDATA / "n36.jpg"))
        self.assertEqual(s["scene"], "battle_running")
        self.assertEqual((s["cost"], s["enemies"], s["life"], s["deploy_left"]), (3, [12, 65], 1, 2))
        self.assertEqual(len(s["cards"]), 6)
        self.assertFalse(any(c["ready"] for c in s["cards"]))  # cost 3 < every card

    def test_paused_2x(self) -> None:
        s = detect_state(_read_rgb(TESTDATA / "r20.jpg"))
        self.assertEqual((s["scene"], s["speed"], s["cost"], s["enemies"]), ("battle_paused", "2x", 46, [7, 15]))

    def test_card_selected_is_slow_and_unknown_readiness(self) -> None:
        s = detect_state(_read_rgb(TESTDATA / "d4.jpg"))
        self.assertEqual((s["speed"], s["cost"], s["enemies"]), ("slow", 16, [2, 15]))
        self.assertTrue(all(c["ready"] is None for c in s["cards"]))

    def test_not_battle(self) -> None:
        self.assertEqual(detect_state(_read_rgb(TESTDATA / "end.jpg")), {"scene": "other"})
        self.assertEqual(detect_state(np.zeros((900, 1600, 3), np.uint8))["scene"], "black")

    def test_fields_subset(self) -> None:
        s = detect_state(_read_rgb(TESTDATA / "m10.jpg"), fields={"cost"})
        self.assertEqual(s, {"scene": "battle_paused", "cost": 30})

    def test_scaled_frame(self) -> None:
        # A 1920x1080 window of the same client is scaled to the 1600x900 reference.
        big = cv2.resize(_read_rgb(TESTDATA / "r20.jpg"), (1920, 1080), interpolation=cv2.INTER_CUBIC)
        s = detect_state(big)
        self.assertEqual((s["cost"], s["enemies"]), (46, [7, 15]))


class TestConditions(unittest.TestCase):
    def test_parse(self) -> None:
        c = parse_condition("cost >= 12")
        self.assertEqual((c.kind, c.key, c.op, c.value), ("num", "cost", ">=", 12.0))
        self.assertTrue(c.check({"cost": 12}))
        self.assertFalse(c.check({"cost": None}))
        self.assertEqual(parse_condition("enemies>=5").key, "killed")
        r = parse_condition("region_changed=lane:20")
        self.assertEqual((r.kind, r.key, r.threshold), ("region", "lane", 20.0))
        self.assertTrue(r.check({"region_diff": {"lane": 25.0}}))
        sc = parse_condition("scene!=battle_running")
        self.assertTrue(sc.check({"scene": "other"}))
        self.assertFalse(sc.check({"scene": "battle_running"}))
        with self.assertRaises(ValueError):
            parse_condition("hp>3")

    def test_tick_counter_wrap(self) -> None:
        tc = TickCounter(px_per_tick=5.0)
        for w in [100, 120, 145, 5, 25, None, 40]:  # phase 20 -> 24 -> 29 -> 1 -> 5 -> (gap) -> 8
            tc.update(w)
        self.assertAlmostEqual(tc.ticks, 18.0, places=1)
        self.assertEqual(tc.gaps, 1)


class _SimBattle(_DummyBackend):
    """A fake game: every capture advances `ticks_per_capture` while running.

    The pause button toggles running. Frames carry a bright square in a region that appears
    once `region_at_tick` ticks have passed.
    """

    def __init__(self, cost: int = 10, phase: int = 5, ticks_per_capture: int = 2, region_at_tick: int | None = None) -> None:
        super().__init__()
        self.cost, self.phase = cost, phase
        self.running = False
        self.tpc = ticks_per_capture
        self.elapsed = 0
        self.region_at_tick = region_at_tick
        self.leave_at_tick: int | None = None

    def click_rel(self, rx: float, ry: float, hold_ms: float = 18.0, force: bool = False) -> dict[str, Any]:
        if [rx, ry] == DEFAULT_BUTTONS["pause_btn"]:
            self.running = not self.running
        return super().click_rel(rx, ry, hold_ms, force)

    def capture_full(self) -> np.ndarray:
        self.events.append(("capture", None))
        if self.running:
            for _ in range(self.tpc):
                self.elapsed += 1
                self.phase += 1
                if self.phase == 30:
                    self.phase, self.cost = 0, self.cost + 1
        img = np.zeros((180, 320, 3), dtype=np.uint8)
        img[0, 0, 0] = self.phase
        img[0, 1, 0] = min(self.cost, 255)
        img[0, 2, 0] = 1 if self.running else 0
        img[0, 3, 0] = 1 if (self.leave_at_tick is not None and self.elapsed >= self.leave_at_tick) else 0
        if self.region_at_tick is not None and self.elapsed >= self.region_at_tick:
            img[20:60, 20:60] = 230
        return img


def _sim_reader(arr: np.ndarray) -> dict[str, Any]:
    if arr[0, 3, 0]:
        return {"scene": "other", "bar_width": None}
    return {
        "scene": "battle_running" if arr[0, 2, 0] else "battle_paused",
        "cost": int(arr[0, 1, 0]),
        "bar_width": int(arr[0, 0, 0]) * 5,
    }


def _sim_cfg() -> dict[str, Any]:
    return {
        "buttons": dict(DEFAULT_BUTTONS),
        "cost_bar_box_rel": [0.85, 0.79, 0.998, 0.85],
        "px_per_tick": 5.0,
        "bar_px_at_phase0": 0.0,
        "hold_ms": 1.0,
        "profile": {},
    }


class TestWaitUntil(unittest.TestCase):
    def _run(self, be: _SimBattle, conds: list[str], **kw: Any) -> dict[str, Any]:
        return run_wait_until(
            be, _sim_cfg(), [parse_condition(c) for c in conds], reader=_sim_reader, settle_ms=0.0,
            opts=ObsOptions(with_state=False), **kw
        )

    def test_cost(self) -> None:
        be = _SimBattle(cost=10, phase=5)
        res = self._run(be, ["cost>=12"])
        self.assertEqual(res["stopped_by"], "cost>=12")
        self.assertEqual(res["at_stop"]["cost"], 12)
        self.assertFalse(be.running)  # paused again
        self.assertEqual(sum(1 for e in be.events if e[0] == "click"), 2)
        # 10+5F -> 12+0F is 55 ticks; polling advances 2 ticks per capture
        self.assertTrue(55 <= res["ticks_at_stop"] <= 57, res)

    def test_ticks_and_region(self) -> None:
        be = _SimBattle(cost=3, phase=0, region_at_tick=40)
        crop = ("lane", [20 / 320, 20 / 180, 60 / 320, 60 / 180])
        res = self._run(be, ["ticks>=100", "region_changed=lane"], crops=[crop])
        self.assertEqual(res["stopped_by"], "region_changed=lane")
        self.assertTrue(40 <= res["ticks_at_stop"] <= 42, res)

    def test_ticks(self) -> None:
        be = _SimBattle(cost=3, phase=28)  # crosses the 29 -> 0 wrap
        res = self._run(be, ["ticks>=90"])
        self.assertEqual(res["stopped_by"], "ticks>=90")
        self.assertTrue(90 <= res["ticks_at_stop"] <= 92, res)

    def test_timeout(self) -> None:
        be = _SimBattle(cost=3)
        clock_t = iter(i * 0.05 for i in range(10_000))  # 50 ms per call
        res = self._run(be, ["cost>=99"], timeout_ms=500, clock=lambda: next(clock_t))
        self.assertEqual(res["stopped_by"], "timeout")
        self.assertFalse(be.running)

    def test_leaves_battle(self) -> None:
        be = _SimBattle(cost=3)
        be.leave_at_tick = 20
        res = self._run(be, ["cost>=99"])
        self.assertEqual(res["stopped_by"], "scene:other")
        # The pause button is not pressed when the battle HUD is gone.
        self.assertEqual(sum(1 for e in be.events if e[0] == "click"), 1)

    def test_requires_paused_battle(self) -> None:
        be = _SimBattle()
        be.running = True
        res = self._run(be, ["cost>=12"])
        self.assertIsNone(res["stopped_by"])
        self.assertIn("paused", res["error"])

    def test_sheet(self) -> None:
        be = _SimBattle(cost=3, phase=0)
        crop = ("lane", [0.0, 0.0, 0.5, 0.5])
        with tempfile.TemporaryDirectory() as td:
            res = run_wait_until(
                be, _sim_cfg(), [parse_condition("ticks>=60")], reader=_sim_reader, settle_ms=0.0, crops=[crop],
                opts=ObsOptions(save_dir=Path(td), with_state=False), sheet_crop="lane", sheet_every_ticks=10,
                sheet_max=4, sheet_width=80,
            )
            self.assertEqual(res["sheet"]["frames"], 4)
            self.assertTrue(Path(res["sheet"]["path"]).exists())

    def test_batch_op_stops_on_timeout(self) -> None:
        be = _SimBattle(cost=3)
        cfg = _sim_cfg()
        import step_ctrl

        orig = step_ctrl.default_reader
        step_ctrl.default_reader = lambda _cfg, _fields: _sim_reader  # type: ignore[assignment]
        try:
            ops = [
                {"op": "wait_until", "until": "cost>=4", "timeout_ms": 2000},
                {"op": "wait_until", "until": ["cost>=99"], "timeout_ms": 1},
                {"op": "click", "rx": 0.5, "ry": 0.5},
            ]
            res = run_batch_ops(be, cfg, ops, opts=ObsOptions(with_state=False))
        finally:
            step_ctrl.default_reader = orig
        self.assertEqual(res[0]["result"]["stopped_by"], "cost>=4")
        self.assertTrue(res[1]["batch_stopped"])
        self.assertEqual(len(res), 2)


class TestObservation(unittest.TestCase):
    def test_skip_unchanged_and_auto_full(self) -> None:
        be = _DummyBackend()
        cfg = _sim_cfg()
        with tempfile.TemporaryDirectory() as td:
            opts = ObsOptions(save_dir=Path(td), full="auto", scale=0.5)
            prev = np.zeros((180, 320, 3), dtype=np.uint8)
            obs, _ = capture_bundle(be, cfg, opts, "after", [("c", [0, 0, 1, 1])], prev_arr=prev)
            self.assertFalse(obs["changed"])
            self.assertEqual(obs["files"], {})
            # Changed + not a battle scene ("black" here is not "other") -> crops only, no full
            obs2, _ = capture_bundle(be, cfg, opts, "after", [("c", [0, 0, 1, 1])], prev_arr=prev + 50)
            self.assertTrue(obs2["changed"])
            self.assertIn("c", obs2["files"])
            self.assertNotIn("full", obs2["files"])
            opts.full = True
            obs3, _ = capture_bundle(be, cfg, opts, "x", [])
            self.assertEqual(obs3["files"]["full"]["size"], [320, 180])  # below MIN_SCALED_WIDTH after scaling


def _sim_reader_cards(arr: np.ndarray) -> dict[str, Any]:
    st = _sim_reader(arr)
    if st["scene"] != "other":
        st["cards"] = [{"x": 300, "ready": st["cost"] >= 10}, {"x": 450, "ready": st["cost"] >= 20}]
        st["enemies"] = [0, 10]
    return st


class TestTimeline(unittest.TestCase):
    def _player(self, be: _SimBattle, events: list[dict[str, Any]], **kw: Any) -> Any:
        from timeline import Player, validate

        tl = {"stage": "SIM", "events": events}
        self.assertEqual(validate(tl), [])
        return Player(be, _sim_cfg(), tl, settle_ms=0.0, reader=_sim_reader_cards, **kw)

    def test_validate_errors(self) -> None:
        from timeline import validate

        errs = validate({"events": [{"op": "deploy", "tick": 5, "at": "cost>=3"}, {"op": "fly", "tick": 1}]})
        self.assertTrue(any("exactly one" in e for e in errs))
        self.assertTrue(any("needs 'card'" in e for e in errs))
        self.assertTrue(any("op must be" in e for e in errs))
        self.assertTrue(any("backwards" in e for e in errs))

    def test_plays_in_order(self) -> None:
        be = _SimBattle(cost=8, phase=0)
        events = [
            {"at": "cost>=10", "op": "deploy", "card": 0, "tile": [800, 400], "dir": "right"},
            {"tick": 120, "op": "skill", "unit": [800, 380], "skill": [1000, 500], "expect": ["cost>=11"]},
        ]
        res = self._player(be, events).play()
        self.assertEqual(res["status"], "done", res)
        self.assertEqual([e["op"] for e in res["played"]], ["deploy", "skill"])
        self.assertGreaterEqual(res["ticks"], 120)
        drags = [e for e in be.events if e[0] == "drag"]
        self.assertEqual(len(drags), 2)  # card -> tile, then the direction swipe
        self.assertAlmostEqual(drags[0][1][2], 0.5)  # tile x = 800 / 1600
        self.assertFalse(be.running)

    def test_stops_on_card_not_ready(self) -> None:
        be = _SimBattle(cost=12, phase=0)
        res = self._player(be, [{"tick": 0, "op": "deploy", "card": 1, "tile": [800, 400], "dir": "up"}]).play()
        self.assertEqual(res["status"], "deviation")
        self.assertIn("not ready", res["deviation"])
        self.assertEqual([e for e in be.events if e[0] == "drag"], [])

    def test_stops_on_failed_expectation(self) -> None:
        be = _SimBattle(cost=5, phase=0)
        res = self._player(be, [{"tick": 30, "op": "speed", "expect": ["killed>=3"]}]).play()
        self.assertEqual(res["status"], "deviation")
        self.assertIn("killed>=3", res["deviation"])

    def test_dry_run_never_clicks(self) -> None:
        be = _SimBattle(cost=1, phase=0)
        events = [{"tick": 500, "op": "deploy", "card": 1, "tile": [800, 400], "dir": "left", "expect": ["cost>=50"]}]
        res = self._player(be, events, dry_run=True).play()
        self.assertEqual(res["status"], "done", res)
        self.assertEqual([e for e in be.events if e[0] in ("click", "drag")], [])


class CostSignTest(unittest.TestCase):
    def test_negative_cost(self) -> None:
        import cv2

        import state_detect as sd
        from ak_window import load_profile

        hud = sd.hud_config(load_profile(str(SCRIPTS_DIR.parent / "knowledge" / "profiles" / "mumu-cn.json")))
        strip = cv2.cvtColor(read_image(TESTDATA / "cost_signs.png"), cv2.COLOR_BGR2RGB)  # real cost boxes, stacked
        h, w = strip.shape[0] // 6, strip.shape[1]
        t = sd.load_templates(hud["template_dir"])
        got = [sd.to_int(sd.read_digits(strip, [0, i * h, w, (i + 1) * h], t, min_h=24, signed=True)) for i in range(6)]
        self.assertEqual(got, [-4, 4, -1, 0, -2, 10])


if __name__ == "__main__":
    unittest.main()
