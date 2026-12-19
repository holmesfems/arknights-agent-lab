"""Check G01 f=7650..7830 (150.0..152.5s) right before (4,3) fish surfaces onto (3,3) at f=7872!"""
import csv
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
TELEM = os.path.join(OUT, "telemetry")
P3 = os.path.join(OUT, "phase3_fish")

world_pts = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 6.0], [0.0, 6.0]], dtype=np.float32)
img_pts_1600 = np.array([[317.0, 173.0], [1283.0, 173.0], [1402.0, 709.0], [198.0, 709.0]], dtype=np.float32)
H_1600 = cv2.getPerspectiveTransform(world_pts, img_pts_1600)
mark_4 = [(3, 1), (3, 2), (4, 2), (4, 3), (5, 3)]

g01_rows = list(csv.DictReader(open(os.path.join(TELEM, "G01_telemetry_v2.csv"), encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/film/G01/battle.mp4")

frames = []
for t in np.arange(150.0, 152.6, 0.22):
    bi = min((i for i, r in enumerate(g01_rows) if r["est_game_t"] != "" and r["mode"] in ("1x", "slow")),
             key=lambda i: abs(float(g01_rows[i]["est_game_t"]) - t))
    if bi not in frames:
        frames.append(bi)

tiles = []
for fi in frames:
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    ok, fr = cap.read()
    if not ok:
        continue
    for tx, ty in mark_4:
        pts = np.array([[[tx, ty], [tx + 1, ty], [tx + 1, ty + 1], [tx, ty + 1]]], dtype=np.float32)
        poly = cv2.perspectiveTransform(pts, H_1600)[0].astype(np.int32)
        cv2.polylines(fr, [poly], True, (0, 220, 220), 1)
        c = cv2.perspectiveTransform(np.array([[[tx + 0.08, ty + 0.90]]], dtype=np.float32), H_1600)[0, 0]
        cv2.putText(fr, f"{tx},{ty}", (int(c[0]), int(c[1])), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
    sub = fr[230:570, 500:960]
    sub = cv2.resize(sub, (int(sub.shape[1] * 0.78), int(sub.shape[0] * 0.78)), interpolation=cv2.INTER_AREA)
    cv2.rectangle(sub, (0, 0), (sub.shape[1], 19), (0, 0, 0), -1)
    cv2.putText(sub, f"G01 f={fi} gt={g01_rows[fi]['est_game_t']}s", (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1)
    tiles.append(sub)
cap.release()
h, w = tiles[0].shape[:2]
cols = 4
rcnt = (len(tiles) + cols - 1) // cols
canvas = np.zeros((rcnt * h, cols * w, 3), dtype=np.uint8)
for k, im in enumerate(tiles):
    rr, cc = divmod(k, cols)
    canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
cv2.imwrite(os.path.join(P3, "exact_G01_HD_pre_f7650_7830.png"), canvas)
print(f"Saved exact_G01_HD_pre_f7650_7830.png ({len(tiles)} tiles)")
