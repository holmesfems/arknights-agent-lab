import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

import hand_templates as ht


class HandTemplateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name) / "手札" / "hand_own"
        self.dest.parent.mkdir()
        dest = patch.object(ht, "DEST", self.dest)
        dest.start()
        self.addCleanup(dest.stop)
        self.frame = Image.new("RGB", (1600, 900))
        self.strip = Image.fromarray(np.random.default_rng(42).integers(
            0, 256, size=(48, 64, 3), dtype=np.uint8))
        self.frame.paste(self.strip, (1375 - 32, 818))

    def test_extract_cli(self):
        path = self.dest.parent / "戦闘.png"
        self.frame.save(path)
        self.assertEqual(ht.main(["extract", str(path), "closure=1375"]), 0)
        with Image.open(self.dest / "closure.png") as result:
            np.testing.assert_array_equal(np.asarray(result), np.asarray(self.strip))
        with self.assertRaisesRegex(ValueError, "already exists"):
            ht.extract(self.frame, ["closure=1375"])

    def test_invalid_batch_writes_nothing(self):
        for invalid in ("../other=1375", "notacard=1375", "sa=20", "sa=1590",
                        "sa=800", "closure=1375"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                ht.extract(self.frame, ["closure=1375", invalid])
            self.assertFalse(self.dest.exists())

    def test_wrong_size(self):
        path = self.dest.parent / "wrong.png"
        self.frame.resize((800, 450)).save(path)
        with self.assertRaisesRegex(ValueError, "1600x900"):
            ht.screenshot(path)

    @unittest.skipUnless(os.name == "nt", "play uses Windows APIs")
    def test_variant_matches_moved_card_in_runner(self):
        import play
        ht.extract(self.frame, ["mantra_b=1375"])
        other = Image.new("RGB", self.frame.size)
        other.paste(self.strip, (412 - 32, 820))
        with patch.object(play, "PORTRAIT_DIR", self.dest), patch.object(play, "_portraits", {}):
            self.assertEqual(play.find_portrait(np.asarray(other), "mantra")[0], 412)
            self.assertEqual(ht.check(other, ["mantra"]), 0)
            self.assertEqual(ht.check(other, ["ines"]), 1)
