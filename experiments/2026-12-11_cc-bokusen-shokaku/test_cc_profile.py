"""Check the 1600x900 profiles and replay paths without opening a real device."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch

import numpy as np

import film
import play


class ProfileTests(unittest.TestCase):
    def test_jp_example_loads_bundled_hud(self):
        profile = json.loads((play.ROOT / "knowledge/profiles/mumu-jp.json").read_text(encoding="utf8"))
        self.assertEqual(profile["calibrated_window_size"], [1600, 900])
        templates = play.state_detect.load_templates(profile["hud"]["template_dir"])
        self.assertTrue(templates.glyphs)
        self.assertIn("btn_pause", templates.buttons)

    def test_wrong_resolution_closes_backend_before_input(self):
        with patch.object(play, "open_backend") as connect:
            backend = connect.return_value
            backend.get_size.return_value = (1280, 720)
            with self.assertRaisesRegex(ValueError, "1600x900"):
                play.Runner(play.DEFAULT_PROFILE, Path("."))
            backend.close.assert_called_once()
            backend.click_rel.assert_not_called()
            backend.drag_rel.assert_not_called()

    def test_replay_resolves_profile_or_uses_legacy_default(self):
        for opts, profile in [([], play.DEFAULT_PROFILE), (["--profile", "test.json"], Path("test.json").resolve())]:
            with self.subTest(opts=opts), tempfile.TemporaryDirectory() as folder, \
                    patch("sys.argv", ["play.py", "p.json", "--out", folder, *opts]), \
                    patch.object(play, "load_plan", return_value={"steps": []}), \
                    patch.object(play, "Runner", return_value=Mock(log_rows=[], alerts=[])) as connect:
                self.assertEqual(play.main(), 0)
                connect.assert_called_once_with(profile, Path(folder))

    def test_recorder_player_and_finish_use_the_same_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            out = root / "tmp/cc/film/demo"
            plan = root / "p.json"
            plan.write_text('{"steps": []}')
            profile = root / "profile with spaces.json"
            profile.write_text("{}")
            argv = ["film.py", "demo", str(plan), "--profile", str(profile), "--record-finish", "--to", "stop"]
            recorder = Mock(returncode=0)
            recorder.poll.return_value = None
            player = MagicMock()
            player.__enter__.return_value = Mock(stdout=['{"id":"u09_shot"}'], returncode=0)
            def spawn(command, **kwargs):
                if "record" in command:
                    (out / "battle.mp4").touch()
                    return recorder
                return player
            with patch("sys.argv", argv), patch.object(film, "ROOT", root), patch("film.time.sleep"), \
                    patch("film.subprocess.Popen", side_effect=spawn) as popen, \
                    patch("film.cv2.VideoCapture") as cap, patch("film.record_finish") as finish:
                cap.return_value.read.return_value = True, np.zeros((8, 8, 3), np.uint8)
                self.assertEqual(film.main(), 0)
                self.assertEqual(popen.call_count, 2)
                for call in popen.call_args_list:
                    command = call.args[0]
                    self.assertEqual(command[command.index("--profile") + 1], profile.resolve())
                self.assertIn("--to", command)
                self.assertEqual(finish.call_args.kwargs["profile"], profile.resolve())


if __name__ == "__main__":
    unittest.main()
