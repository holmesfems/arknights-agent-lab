import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from board_preview import preview
from chart_ops import OpFailed


class PreviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "戦闘"
        self.folder.mkdir()
        self.out = self.folder / "見本"
        self.normal, self.tilted = self.folder / "normal.png", self.folder / "tilted.png"
        Image.new("RGB", (320, 180)).save(self.normal)
        Image.new("RGB", (640, 360)).save(self.tilted)
        calibration = {"tiles": [[0, 0], [4, 0], [4, 2], [0, 2]],
                       "px": [[80, 40], [240, 40], [240, 140], [80, 140]]}
        self.data = {"ref_size": [320, 180], "views": {
            "normal": calibration, "tilted": {**calibration, "exact": {"2,1": [100, 50]}}}}

    def render(self, pos=(2, 1)):
        step = {"id": "go", "op": "deploy", "name": "マントラ", "pos": pos}
        chart, board = self.folder / "chart.json", self.folder / "board.json"
        chart.write_text(json.dumps({"format": "chart/1", "steps": [step]}), encoding="utf-8")
        board.write_text(json.dumps(self.data), encoding="utf-8-sig")
        preview(board, chart, self.normal, self.tilted, self.out)

    def test_projection_exact_and_scale(self):
        self.render()
        for path, point in [(self.normal, (160, 90)), (self.tilted, (200, 100))]:
            with Image.open(self.out / path.name) as image:
                self.assertEqual(image.getpixel(point), (0, 255, 255))
            with Image.open(path) as original:
                self.assertIsNone(original.getbbox())

    def test_incomplete_calibration(self):
        self.data["views"]["tilted"]["px"] = [[None, None]] * 4
        with self.assertRaisesRegex(ValueError, "tilted"):
            self.render()
        self.assertFalse(self.out.exists())

    def test_bad_aspect(self):
        Image.new("RGB", (320, 240)).save(self.tilted)
        with self.assertRaisesRegex(ValueError, "aspect"):
            self.render()
        self.assertFalse(self.out.exists())

    def test_bad_anchors(self):
        for bad in ([[1, 1], [2, 2], [3, 3], [4, 4]],
                    [[0, 0], [1, 0], [0, 2], [0, 0]],
                    [[0, 0], [1, 0], [0, 2], [320, 180]]):
            with self.subTest(px=bad):
                self.data["views"]["normal"]["px"] = bad
                with self.assertRaisesRegex(ValueError, "normal"):
                    self.render()
                self.assertFalse(self.out.exists())

    def test_tile_out_of_bounds(self):
        with self.assertRaises(OpFailed):
            self.render([20, 1])
        self.assertFalse(self.out.exists())

    def test_no_overwrite(self):
        self.out = self.folder
        before = self.normal.read_bytes()
        with self.assertRaises(FileExistsError):
            self.render()
        self.assertEqual(self.normal.read_bytes(), before)
