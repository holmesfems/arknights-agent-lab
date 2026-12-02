"""Unit tests for offline logic in scripts/ (no live game window required)."""

from __future__ import annotations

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

from ak_backend import GameBackend, crop_relative
from ak_mumu import decode_rgba_framebuffer
from ak_recorder import record_loop
from ak_window import interpolate_points, rel_box_to_screen, rel_to_screen
from cost_bar import compute_tick_delta, estimate_px_per_tick, measure_cost_bar_array
from fk_video import build_ticks_from_bar_widths, cmd_frame, cmd_sheet, cmd_timeline
from step_ctrl import DEFAULT_BUTTONS, run_batch_ops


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
            res = run_batch_ops(be, cfg, ops, save_dir=Path(td))
            self.assertEqual(len(res), 4)
            self.assertEqual([e[0] for e in be.events], ["click", "drag", "capture"])
            self.assertTrue((Path(td) / "final_full.png").exists())


if __name__ == "__main__":
    unittest.main()
