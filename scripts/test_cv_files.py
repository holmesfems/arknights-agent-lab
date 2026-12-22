import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from cv_files import read_image, write_image


class ImageFileTests(unittest.TestCase):
    def test_non_ascii_path_and_grayscale(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "戦闘 01.png"
            self.assertIsNone(read_image(p))
            p.touch()
            self.assertIsNone(read_image(p))
            img = np.full((100, 120, 3), (15, 37, 42), np.uint8)
            write_image(p, img)
            np.testing.assert_array_equal(read_image(p), img)
            np.testing.assert_array_equal(read_image(p, cv2.IMREAD_GRAYSCALE),
                                          cv2.imdecode(np.frombuffer(p.read_bytes(), np.uint8), 0))
