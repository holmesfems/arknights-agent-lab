"""Offline coverage of chart -> stage calibration -> device operations."""

from contextlib import redirect_stderr, redirect_stdout
from functools import partial
from io import StringIO
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

import numpy as np

from chart import load_chart
from chart_board import Board, VIEWS, plan_tiles, resolve_board
from chart_device import DeviceOps
from step_ctrl import DEFAULT_BUTTONS
import test_chart as fake
import timeline


class BoardTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "a.board.json"
        self.data = {"stage": "SAMPLE", "ref_size": [1600, 900], "views": {
            view: {"exact": {"2,1": fake.project(2, 1, view == "tilted"),
                             "3,2": fake.project(3, 2, view == "tilted")}} for view in VIEWS}}
        self.path.write_text(json.dumps(self.data), encoding="utf-8-sig")

    def test_exact_stage_and_explicit_override(self):
        chart = fake.sample()
        board = resolve_board(chart, directory=self.root)
        self.assertEqual(board.stage, chart.stage)
        with self.assertRaisesRegex(ValueError, "conflicts"):
            resolve_board(chart, self.path, "different")
        with self.assertRaisesRegex(ValueError, "conflicts"):
            resolve_board(fake.chart_of(*chart.steps), self.path)
        with self.assertRaisesRegex(ValueError, "no board"):
            resolve_board(fake.chart_of(*chart.steps), directory=self.root)
        (self.root / "b.board.json").write_bytes(self.path.read_bytes())
        with self.assertRaisesRegex(ValueError, "multiple"):
            resolve_board(chart, directory=self.root)
        self.assertEqual(resolve_board(chart, self.path).stage, chart.stage)
        del self.data["stage"]
        self.path.write_text(json.dumps(self.data), encoding="utf-8")
        self.assertEqual(resolve_board(chart, self.path).stage, chart.stage)

    def test_invalid_calibration(self):
        for key, point in (("1,2", [1600, 5]), ("-1,2", [0, 0]), ("1,2", [None, 1]),
                           ("1", [55, 2]), ("1,2", [1, 2, 3]), ("2,01", [0, 0])):
            with self.subTest(key=key, point=point), self.assertRaises(ValueError):
                with patch.dict(self.data["views"]["normal"]["exact"], {key: point}):
                    Board(self.data)
        for extra in ({"calibrated": False}, {"px": []}, {"tiles": []}, {"exact": {}}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                with patch.dict(self.data["views"]["tilted"], extra):
                    Board(self.data)

    def test_missing_tile_stops_before_profile_or_backend_even_on_branch(self):
        del self.data["views"]["tilted"]["exact"]["3,2"]
        self.path.write_text(json.dumps(self.data), encoding="utf-8")
        with (patch("timeline.open_backend") as backend, patch("timeline.resolve_config") as cfg,
              redirect_stderr(StringIO()) as err, self.assertRaises(SystemExit)):
            timeline.main(["play", str(fake.SAMPLE), "--board", str(self.path), "--roster", "unused"])
        self.assertIn("b_in", err.getvalue())
        self.assertIn("tilted", err.getvalue())
        cfg.assert_not_called()
        backend.assert_not_called()

    def test_raw_chart_plan_never_opens_backend(self):
        raw = self.root / "raw.json"
        raw.write_text(json.dumps({"format": "chart/1", "steps": [
            {"id": "in", "name": "A", "op": "deploy", "pos": [9, 4], "facing": "left"},
            {"id": "out", "name": "A", "op": "retreat"}]}), encoding="utf-8")
        before = raw.read_bytes()
        with (patch("timeline.open_backend") as backend, patch("timeline.resolve_config") as cfg,
              redirect_stdout(StringIO()) as out):
            self.assertEqual(timeline.main(["plan", str(raw), "--stage", "緊急授業"]), 0)
        self.assertEqual(json.loads(out.getvalue()), {"stage": "緊急授業", "ref_size": [1600, 900],
                         "tiles": {"9,4": {"tilted": [1184, 450], "normal": [1116, 476]}}})
        self.assertEqual(before, raw.read_bytes())
        cfg.assert_not_called()
        backend.assert_not_called()

    def play_fake(self, game, chart, *args):
        cfg = {"profile": {}, "buttons": dict(DEFAULT_BUTTONS), "hold_ms": 18.0}
        ops = partial(DeviceOps, wall=lambda: game.wall_s, sleep_ms=game.pass_ms)
        with (patch("timeline.open_backend", return_value=game), patch("timeline.resolve_config", return_value=cfg),
              patch("chart_device.DeviceOps", ops), patch("chart_device.screen_reader", return_value=game.read),
              patch("squad_roster.Roster.load"), redirect_stdout(StringIO()) as out):
            self.assertEqual(timeline.main(["play", str(chart), "--roster", "unused", *args]), 0, out.getvalue())
        return json.loads(out.getvalue())

    def test_play_using_fake_game(self):
        game = fake.FakeGame(size=(1280, 720), hand="CBA")
        self.play_fake(game, fake.SAMPLE, "--board", str(self.path))
        self.assertEqual(game.actions(), [("deploy", "A", ((2, 1), "right")), ("skill", "A", None),
                                          ("retreat", "A", None)])

    def test_video_does_not_change_operations(self):
        game = fake.FakeGame(size=(1280, 720), hand="CBA")
        caller = threading.current_thread()

        def capture():
            if threading.current_thread() is caller:
                game.pass_ms(9)
            return np.zeros((90, 160, 3), np.uint8)

        folder = self.root / "clip"
        with patch.object(game, "capture_full", capture):
            result = self.play_fake(game, fake.SAMPLE, "--board", str(self.path), "--record-video", str(folder))
        self.assertEqual(result["recording"], str(folder))
        self.assertEqual(game.actions(), [("deploy", "A", ((2, 1), "right")), ("skill", "A", None),
                                          ("retreat", "A", None)])
        markers = [json.loads(s) for s in (folder / "index.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sum(m["kind"] == "drag" for m in markers), 2)
        self.assertEqual([m["slots"] for m in markers if "slots" in m], [5, 5, 6])
        self.assertTrue((folder / "battle.meta.json").exists())

    def test_lesson_uses_its_own_board_for_drag_then_tap(self):
        lesson = Path(__file__).resolve().parents[1] / "experiments/2026-12-22_is5-sarkaz-d10/lesson.chart.json"
        game = fake.FakeGame(start_dp=23)
        name = "ウィシャデル"
        game.hand = [name]

        def tile_at(x, y, tilted):
            self.assertEqual((round(x), round(y)), (1184, 450) if tilted else (1116, 476))
            return 9, 4

        with patch.dict(fake.COST, {name: 23}), patch.object(game, "_tile_at", side_effect=tile_at):
            self.assertEqual(self.play_fake(game, lesson)["stage"], "緊急授業")
        self.assertEqual(game.actions(), [("deploy", name, ((9, 4), "left")), ("skill", name, None)])

    def test_wrong_aspect_stops_before_input(self):
        game = fake.FakeGame(size=(800, 600))
        with self.assertRaisesRegex(SystemExit, "aspect ratio"):
            self.play_fake(game, fake.SAMPLE, "--board", str(self.path))
        self.assertEqual(game.wall_s, 0)

    def test_is5_openings(self):
        root = Path(__file__).resolve().parents[1] / "experiments"
        charts = sorted(root.glob("*_is5-sarkaz-d10/*.chart.json"))
        days = {path.parent.name.split("_")[0] for path in charts}
        self.assertTrue({"2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25"} <= days)
        for path in charts:
            with self.subTest(chart=path.relative_to(root)):
                chart = load_chart(json.loads(path.read_text(encoding="utf-8")))
                board = resolve_board(chart)
                self.assertEqual(chart.stage, board.stage)
                self.assertTrue(plan_tiles(chart, board)["tiles"])


if __name__ == "__main__":
    unittest.main()
