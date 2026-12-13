"""Phase 2 inventory & D02 HD visual extraction of Cloud Thief trajectories (Wave 1+2: 15..43.5s, Wave 3: 100..140s)."""
import csv
import json
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
P2 = os.path.join(OUT, "phase2_flying")
os.makedirs(P2, exist_ok=True)

# 1. Check candidate flying-enemy videos
cands = [
    "tmp/cc/birds.mp4",
    "tmp/cc/prebird1.mp4",
    "tmp/cc/prebird2.mp4",
    "tmp/cc/prebird3.mp4",
    "tmp/cc/slow8.mp4",
    "tmp/cc/chainfast1.mp4",
    "tmp/cc/film/H01/battle.mp4",
    "tmp/cc/film/D02/battle.mp4",
    "tmp/cc/film/E05/battle.mp4",
]
print("=== CANDIDATE FLYING-ENEMY VIDEOS ===")
for p in cands:
    if os.path.exists(p):
        cap = cv2.VideoCapture(p)
        w, h, fps, n = int(cap.get(3)), int(cap.get(4)), cap.get(5), int(cap.get(7))
        cap.release()
        print(f"  {p:35s} {w}x{h} fps={fps:.2f} frames={n} dur={n/fps if fps else 0:.1f}s")

# Check lab-left/mid/right contents
for d in ["lab-left", "lab-left2", "lab-mid", "lab-mid-b", "lab-right", "lab-watch"]:
    p = f"tmp/cc/{d}"
    if os.path.isdir(p):
        files = os.listdir(p)
        print(f"  dir {p}: {len(files)} files, sample={files[:6]}")

# 2. Extract D02 30fps HD opening Cloud Thieves (15.0s .. 43.2s) zoomed tightly on (7,2)..(11,5)
d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")

def find_near(rows_meta, ts):
    res = []
    for t in ts:
        bi, bd = None, 999.0
        for i, r in enumerate(rows_meta):
            if r["est_game_t"] != "" and r["mode"] in ("1x", "slow"):
                d = abs(float(r["est_game_t"]) - t)
                if d < bd:
                    bd = d
                    bi = i
        if bi is not None and bi not in res:
            res.append(bi)
    return res

def make_sheet(cap, frames, box, out_path, cols=5, zoom=0.65, rows_meta=None, prefix="D02"):
    x1, y1, x2, y2 = box
    tiles = []
    for fi in frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        if not ok:
            continue
        sub = fr[y1:y2, x1:x2]
        if zoom != 1.0:
            sub = cv2.resize(sub, (int(sub.shape[1] * zoom), int(sub.shape[0] * zoom)), interpolation=cv2.INTER_AREA)
        r = rows_meta[fi] if rows_meta and fi < len(rows_meta) else {}
        gt = r.get("est_game_t", "")
        lbl = f"{prefix} f={fi} gt={gt}s"
        cv2.rectangle(sub, (0, 0), (sub.shape[1], 22), (0, 0, 0), -1)
        cv2.putText(sub, lbl, (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(sub)
    h, w = tiles[0].shape[:2]
    rcnt = (len(tiles) + cols - 1) // cols
    canvas = np.zeros((rcnt * h, cols * w, 3), dtype=np.uint8)
    for k, im in enumerate(tiles):
        rr, cc = divmod(k, cols)
        canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
    cv2.imwrite(out_path, canvas)
    print(f"Saved {out_path} ({len(tiles)} tiles)")

# A: D02 Wave 2 spawn (15..22s) + stones & movement (24..43.2s)
f_a = find_near(d02_rows, [15.0, 16.0, 17.0, 18.0, 19.0, 21.0, 25.0, 27.0, 28.0, 29.0, 30.0, 31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 38.0, 40.0, 42.5])
make_sheet(cap, f_a, (1050, 220, 1580, 770), os.path.join(P2, "D02_HD_thieves_15_42s.png"), cols=5, zoom=0.65, rows_meta=d02_rows)

# B: D02 Wave 3 Cloud Thieves (100..140s) BOTH right column (x=8..10) and left column (x=0..2)!
f_b_right = find_near(d02_rows, [111.0, 112.0, 113.0, 114.0, 115.0, 116.0, 117.0, 118.0, 119.0, 120.0, 122.0, 124.0, 126.0, 128.0, 130.0])
make_sheet(cap, f_b_right, (1050, 220, 1580, 770), os.path.join(P2, "D02_HD_wave3_right_111_130s.png"), cols=5, zoom=0.65, rows_meta=d02_rows)

f_b_left = find_near(d02_rows, [120.0, 124.0, 127.0, 129.0, 131.0, 133.0, 135.0, 136.5, 138.0, 139.0, 139.8, 140.5])
make_sheet(cap, f_b_left, (120, 100, 620, 770), os.path.join(P2, "D02_HD_wave3_left_120_140s.png"), cols=4, zoom=0.60, rows_meta=d02_rows)

cap.release()
