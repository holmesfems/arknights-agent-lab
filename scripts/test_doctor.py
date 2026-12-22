"""First-run smoke tests without any emulator or user-specific configuration."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import doctor


class DoctorTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.log = StringIO()
        for context in (redirect_stdout(self.log), redirect_stderr(self.log)):
            context.__enter__()
            self.addCleanup(context.__exit__, None, None, None)

    def test_default_and_init_are_offline(self):
        dest = self.root / "local.json"
        with patch("doctor.LOCAL", dest), patch("doctor.check_profile") as check, patch("doctor.capture") as shot:
            self.assertEqual(doctor.main([]), 0)
            self.assertFalse(dest.exists())
            self.assertIn("0/65", self.log.getvalue())
            self.assertEqual(doctor.main(["--init-jp"]), 0)
            self.assertEqual(json.loads(dest.read_bytes())["backend"], "mumu")
            dest.write_bytes(b"custom")
            self.assertEqual(doctor.main(["--init-jp"]), 0)
            self.assertEqual(dest.read_bytes(), b"custom")
            check.assert_not_called()
            shot.assert_not_called()

    def test_no_capture_on_profile_error(self):
        with patch("doctor.capture") as shot:
            self.assertEqual(doctor.main(["--profile", str(self.root / "missing.json"),
                                          "--capture", str(self.root / "missing.png")]), 1)
            shot.assert_not_called()

    def test_missing_package(self):
        with patch("doctor.importlib.import_module", side_effect=ImportError("no package")):
            self.assertEqual(doctor.main([]), 1)
            self.assertIn("scripts/requirements.txt", self.log.getvalue())

    def test_requires_explicit_profile(self):
        with self.assertRaises(SystemExit):
            doctor.main(["--capture", "screen.png"])

    def test_profile_check_has_no_connection(self):
        dll = self.root / "nx_main/sdk/external_renderer_ipc.dll"
        dll.parent.mkdir(parents=True)
        dll.touch()
        profile = self.root / "local.json"
        profile.write_text(json.dumps({**json.loads(doctor.SAMPLE.read_bytes()), "mumu_root": str(self.root)}))
        with patch("ak_backend.open_backend") as backend:
            self.assertEqual(doctor.main(["--profile", str(profile)]), 0)
            backend.assert_not_called()

    def test_capture_only_and_no_overwrite(self):
        dest = self.root / "画像.png"
        with patch("ak_backend.open_backend") as backend:
            be = backend.return_value.__enter__.return_value
            be.capture_full.return_value = np.zeros((450, 800, 3), np.uint8)
            with self.assertRaisesRegex(ValueError, "1600x900"):
                doctor.capture({"profile": {}}, dest)
            self.assertFalse(dest.exists())
            be.capture_full.return_value = np.zeros((900, 1600, 3), np.uint8)
            doctor.capture({"profile": {}}, dest)
            self.assertTrue(dest.is_file())
            with self.assertRaises(ValueError):
                doctor.capture({"profile": {}}, dest)
            self.assertEqual(be.capture_full.call_count, 2)
            be.click_rel.assert_not_called()
            be.drag_rel.assert_not_called()

    def test_video(self):
        import cv2
        path = self.root / "test.mp4"
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30, (128, 80))
        try:
            writer.write(np.zeros((80, 128, 3), np.uint8))
        finally:
            writer.release()
        self.assertEqual(doctor.main(["--video", str(path)]), 0)
        self.assertIn("128x80", self.log.getvalue())
        self.assertEqual(doctor.main(["--video", str(self.root / "missing.mp4")]), 1)


if __name__ == "__main__":
    unittest.main()
