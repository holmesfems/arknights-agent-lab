"""Lay out frames of a video on one sheet with the time printed on each.

python video_sheet.py VIDEO OUT.jpg [--cols 3] [--width 640] T1 T2 ...
Times are seconds of the video.
"""
import argparse

import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("out")
ap.add_argument("times", nargs="+", type=float)
ap.add_argument("--cols", type=int, default=3)
ap.add_argument("--width", type=int, default=640)
a = ap.parse_args()

cap = cv2.VideoCapture(a.video)
tiles = []
for t in a.times:
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, f = cap.read()
    if not ok:
        f = np.zeros((360, 640, 3), np.uint8)
    h = int(f.shape[0] * a.width / f.shape[1])
    f = cv2.resize(f, (a.width, h))
    cv2.putText(f, f"{t:.2f}s", (8, 34), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 0), 5)
    cv2.putText(f, f"{t:.2f}s", (8, 34), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 255, 255), 2)
    tiles.append(f)
h = max(t.shape[0] for t in tiles)
while len(tiles) % a.cols:
    tiles.append(np.zeros_like(tiles[0]))
rows = [np.hstack(tiles[i:i + a.cols]) for i in range(0, len(tiles), a.cols)]
cv2.imwrite(a.out, np.vstack(rows))
print(a.out)
