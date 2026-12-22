"""Exercise the handoff entirely with fake time and local frames, without a game."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np

import finish_watch as finish
import reenter
from cv_files import write_image


class FinishTests(unittest.TestCase):
    def test_candidates(self):
        for row in ({"enemies": [56, 57]}, {"enemies": [57, 57]}, {"id": "x10_bagpipe2"},
                    {"id": "u09_shot"}, {"id": "v16_to_end"}):
            self.assertTrue(finish.is_deep(row))
        for row in ({}, {"enemies": None}, {"enemies": ["?", 57]}, {"enemies": [55, 57]}):
            self.assertFalse(finish.is_deep(row))

    def test_long_pause_and_transient_results_do_not_close_video(self):
        seconds = [0.0]
        def sample():
            t = seconds[0]
            if t < 180 or 181 < t < 184:
                return None
            if t < 186:
                return "new_record"
            return "result"
        def advance(dt):
            seconds[0] += dt
        result = finish.wait_for_result(sample, lambda: "timeout" if seconds[0] > 195 else None,
                                        clock=lambda: seconds[0], sleep=advance)
        self.assertEqual(result, ("result", "confirmed"))
        self.assertEqual(seconds[0], 189)

    def test_explicit_stop_before_identification(self):
        sample = Mock(return_value="contract")
        self.assertEqual(finish.wait_for_result(sample, lambda: "stop-file"), (None, "stop-file"))
        sample.assert_not_called()

    def test_two_regions_and_no_flat_templates(self):
        with tempfile.TemporaryDirectory() as folder:
            cc = Path(folder)
            d = cc / "clear920"
            d.mkdir()
            frame = np.zeros((900, 1600, 3), np.uint8)
            write_image(d / "result.png", frame)
            self.assertFalse(finish.load_templates(cc))
            rng = np.random.default_rng(920)
            for x, y, x1, y1 in finish._REGIONS["new_record"]:
                frame[y:y1, x:x1] = rng.integers(0, 256, size=(y1-y, x1-x, 3), dtype=np.uint8)
            write_image(d / "new_record.png", frame)
            refs = finish.load_templates(cc)
            self.assertEqual(finish.result_scene(frame, refs), "new_record")
            frame[y:y1, x:x1] = 0
            self.assertIsNone(finish.result_scene(frame, refs))
            self.assertIsNone(finish.result_scene(frame[::2, ::2], refs))

    def test_reentry_stops_if_human_has_navigated_away(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            (d / "finish.json").write_text('{"reason":"confirmed"}')
            (d / "contract.png").touch()
            (d / "squad_support.png").touch()
            profile = Path("my profile.json")
            runner = Mock()
            runner.frame.return_value = np.zeros((900, 1600, 3), np.uint8)
            runner.state.return_value = dict(scene="other")
            with patch.object(reenter.play, "Runner", return_value=runner) as connect, \
                 patch.object(reenter.sys, "argv", ["reenter.py", str(d), "--profile", str(profile)]), \
                 patch.object(reenter, "score", return_value=0), \
                 patch.object(reenter, "TPL", d), patch("reenter.read_image"):
                self.assertEqual(reenter.main(), 1)
                connect.assert_called_once_with(profile.resolve(), d)
            runner.tap.assert_not_called()
            runner.close.assert_called_once()

    def test_missing_templates_prevent_reentry(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(reenter.play, "Runner") as connect, \
                patch.object(reenter.sys, "argv", ["reenter.py"]), patch.object(reenter, "TPL", Path(folder)):
            self.assertEqual(reenter.main(), 1)
            connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
