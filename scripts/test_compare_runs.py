"""Run with python -m unittest discover -s scripts -p test_compare_runs.py."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

from compare_runs import Movie, check


class ReviewTest(unittest.TestCase):
    def test_random_access(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "battle.mp4"
            writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30, (128, 80))
            self.assertTrue(writer.isOpened())
            try:
                for n in range(65):
                    writer.write(np.full((80, 128, 3), 10+3*n, np.uint8))
            finally:
                writer.release()
            path.with_suffix(".frames.csv").write_text(
                "frame,elapsed_sec\n" + "".join(f"{i},{i*.05}\n" for i in range(65)))
            path.with_name("index.jsonl").write_text('{"wall_s":1.01,"id":"cat","cost":5}\n')
            m = Movie(path)
            try:
                self.assertEqual(m.events()[0][0], 20)
                self.assertEqual(m.nearest(-1), 0)
                self.assertEqual(m.nearest(9999), 64)
                for n in (0, 35, 12, 11, 64, 0):
                    frame = cv2.imdecode(np.frombuffer(m.frame(n), np.uint8), 1)
                    self.assertLess(abs(frame.mean()-(10+n*3)), 7)
                with self.assertRaises(ValueError):
                    m.frame(65)
            finally:
                m.cap.release()

    def test_coordinates(self):
        videos = [SimpleNamespace(count=10), SimpleNamespace(count=20)]
        item = dict(kind="誘導・起爆", at=[0, 19], text="先頭だけ離脱", pins=[[0, 1], None])
        check(dict(anchors=[[0, 2], [9, 18]], notes=[item]), videos)
        for bad in ([[1, 2], [2, 1]], [[0, 1], [0, 5]], [[-1, 0]], [[10, 0]]):
            with self.assertRaises(ValueError):
                check(dict(anchors=bad, notes=[]), videos)
        with self.assertRaises(ValueError):
            check(dict(anchors=[], notes=[dict(item, pins=[None, [1.01, .1]])]), videos)
