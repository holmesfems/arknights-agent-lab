"""Synthetic captures only. No emulator, network, or audio."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import numpy as np

from battle_recording import BattleRecording
from compare_runs import Movie
from recording_review import read_clip, render


def rgb():
    return np.zeros((90, 160, 3), dtype=np.uint8)


class RecordingTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.clip = self.root / "run"

    def test_input_and_outcome_share_capture_clock(self):
        with BattleRecording(self.clip, rgb, fps=30, scale=.5, max_seconds=5) as rec:
            request = rec.mark("配置", kind="tap", px=[40, 20])
            time.sleep(.11)
            actual = rec.mark("確認", kind="seen", cost=0, enemies=[0, 39], life=9, slots=1)
        self.assertGreater(actual, request)
        self.assertEqual(rec.summary["size"], [80, 44])
        self.assertGreater(rec.summary["max_gap_sec"], 0)
        self.assertEqual(rec.summary["written"], rec.summary["captured"])
        with self.assertRaises(RuntimeError):
            rec.mark("after close")
        with self.assertRaises(FileExistsError):
            with BattleRecording(self.clip, rgb):
                self.fail()
        movie = Movie(self.clip / "battle.mp4")
        try:
            self.assertEqual(len(movie.times), movie.count)
            self.assertEqual([n for n, _ in movie.events()],
                             [movie.nearest(request), movie.nearest(actual)])
            self.assertIn("配置", movie.events()[0][1])
            movie.frame(movie.count - 1)
        finally:
            movie.cap.release()
        clip = read_clip(self.clip, self.root,
                         {"run": {"highlights": [[1, "</script>"]]}}, convert=False)
        self.assertEqual(len(clip["events"]), 3)
        self.assertEqual(next(e["cost"] for e in clip["events"] if e["kind"] == "seen"), 0)
        self.assertEqual(render([clip]).count("</script>"), 1)
        with self.assertRaises(ValueError):
            read_clip(self.clip, self.root, {"run": {"highlights": [[-1, "bad"]]}}, convert=False)

    def test_recording_stops_when_input_raises(self):
        with self.assertRaisesRegex(ValueError, "scene"):
            with BattleRecording(self.clip, rgb) as rec:
                rec.mark("guard")
                raise ValueError("scene")
        self.assertFalse(rec._thread.is_alive())
        meta = json.loads((self.clip / "battle.meta.json").read_text(encoding="utf-8"))
        self.assertGreater(meta["written"], 0)

    def test_capture_failure_is_reported(self):
        def broken():
            raise OSError("capture lost")

        with self.assertRaisesRegex(RuntimeError, "capture lost"):
            with BattleRecording(self.clip, broken):
                self.fail()

    def test_writer_error_is_reported(self):
        with patch("ak_recorder.measure_cost_bar_array", side_effect=OSError("writer failed")):
            with self.assertRaisesRegex(RuntimeError, "writer failed"):
                with BattleRecording(self.clip, rgb, track_cost_bar=True, max_seconds=1):
                    pass

    def test_time_limit_blocks_new_markers(self):
        with BattleRecording(self.clip, rgb, max_seconds=.08) as rec:
            rec._thread.join(2)
            self.assertFalse(rec._thread.is_alive())
            with self.assertRaises(RuntimeError):
                rec.mark("expired")


if __name__ == "__main__":
    unittest.main()
