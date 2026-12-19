"""Automated pixel detector to find EXACT frame (9,2) '兵' disappears in Run 50,
and check where initial (9,2) '兵' exists/disappears across multiple recordings (run50, D02, water8, B01, G01)."""
import csv
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
EV = os.path.join(OUT, "run50_evidence")

rows = list(csv.DictReader(open(os.path.join(OUT, "telemetry/run50_telemetry_v2.csv"), encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/rec/run50.mp4")

# Measure (9,2) tile patch in run50 (800x450):
# First find exact pixel box of (9,2) from run50_full_f0038.png by checking orange/red '兵' glow around x=605..670, y=155..205
cap.set(cv2.CAP_PROP_POS_FRAMES, 38)
_, f38 = cap.read()
# Save a small annotated calibration image of right side with 20px grid so we know exact pixel coords of (9,2)
cal = f38[80:380, 550:780].copy()
for x in range(0, cal.shape[1], 20):
    cv2.line(cal, (x, 0), (x, cal.shape[0]), (80, 80, 80), 1)
    cv2.putText(cal, str(550 + x), (x + 1, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 255, 255), 1)
for y in range(0, cal.shape[0], 20):
    cv2.line(cal, (0, y), (cal.shape[1], y), (80, 80, 80), 1)
    cv2.putText(cal, str(80 + y), (1, y + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 255, 255), 1)
cv2.imwrite(os.path.join(EV, "run50_right_pixel_grid.png"), cal)

# Scan f=35..500 in run50 for the tile (9,2) patch (x=615..665, y=162..202) orange/gold score (R-B)
# Wait let's inspect frames f=325..425 every 4 frames first!
frames_325_430 = [fi for fi in range(325, 435, 4) if rows[fi]["mode"] in ("1x", "slow")][:24]
tiles = []
for fi in frames_325_430:
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    ok, fr = cap.read()
    if not ok:
        continue
    sub = fr[125:315, 590:765]
    sub = cv2.resize(sub, (int(sub.shape[1] * 1.8), int(sub.shape[0] * 1.8)), interpolation=cv2.INTER_CUBIC)
    r = rows[fi]
    cv2.rectangle(sub, (0, 0), (sub.shape[1], 20), (0, 0, 0), -1)
    cv2.putText(sub, f"run50 f={fi} gt={r['est_game_t']}s", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1)
    tiles.append(sub)
h, w = tiles[0].shape[:2]
cols = 6
rcnt = (len(tiles) + cols - 1) // cols
canvas = np.zeros((rcnt * h, cols * w, 3), dtype=np.uint8)
for k, im in enumerate(tiles):
    rr, cc = divmod(k, cols)
    canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
cv2.imwrite(os.path.join(EV, "run50_bing_9_2_f325_430.png"), canvas)
print(f"Saved run50_bing_9_2_f325_430.png ({len(tiles)} tiles)")
cap.release()
