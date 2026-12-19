"""Phase 2: Check lab-watch/lab-right, calibrate 1600x900 board homography on D02,
and extract precise Cloud Thief tracking data & visual verification overlays across:
1. D02 (30fps HD): Wave 1 (31..42.9s, WITH Wang stones)
2. D02 (30fps HD): Wave 3 (110.5..116s UN-SLOWED flight + 116..139.8s WITH Wang stones & stolen 兵)
3. Run 50 (4fps): Wave 3 (110..150s WITHOUT Wang stones — pure un-slowed flight + teleport!)
4. birds.mp4 & prebird1.mp4 & slow8.mp4: opening Wave 1 stone detonation & thief kill/teleport timing!
"""
import csv
import json
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
P2 = os.path.join(OUT, "phase2_flying")
os.makedirs(P2, exist_ok=True)

# 1. Inspect lab-watch & lab-right
for name in ["lab-watch", "lab-right"]:
    p = f"tmp/cc/{name}.json"
    if os.path.exists(p):
        d = json.load(open(p, encoding="utf-8"))
        steps = d.get("steps", [])
        print(f"=== {name}: {len(steps)} steps ===")
        for s in steps:
            if any(k in str(s) for k in ["stone", "sample", "frame", "wang", "bird"]):
                print(" ", s)
        print("  files:", sorted(os.listdir(f"tmp/cc/{name}"))[:12])

# 2. Check exact stone placement & detonation frames in D02 (20..44s)
d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
print("\n=== D02 cuts.csv stone steps (0..45s) ===")
for row in csv.DictReader(open("tmp/cc/film/D02/cuts.csv", encoding="utf-8-sig")):
    t = float(row["戦闘秒"])
    if t <= 52.0:
        print(f"  vt={float(row['録画秒目安']):6.2f}s log_t={t:6.2f}s op={row['操作']:18s} kills={row['撃破']} cost={row['コスト']}")

# 3. Extract D02 calibration frame (f=539, gt=0.504s) right half with 50px grid for exact homography corner picking
cap = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
cap.set(cv2.CAP_PROP_POS_FRAMES, 539)
_, fr = cap.read()
cal = fr.copy()
for x in range(0, 1600, 100):
    cv2.line(cal, (x, 0), (x, 900), (0, 180, 180), 1)
    cv2.putText(cal, str(x), (x + 2, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
for y in range(0, 900, 100):
    cv2.line(cal, (0, y), (1600, y), (0, 180, 180), 1)
    cv2.putText(cal, str(y), (4, y + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
cv2.imwrite(os.path.join(P2, "D02_1600x900_pixel_grid.png"), cal)

# 4. Measure EXACT stone detonation (golden column flash brightness) on x=9 in D02 from 20s to 44s!
# Sample column x=1320..1460, y=300..740 across all battle frames in [20s..44s]
print("\n=== D02 STONE CHAIN DETONATIONS ON x=9 (20..44s) ===")
# Find frames where gt in [20, 44]
in_peak = False
peak_start = None
peak_max = (0, 0, 0.0)
for i, r in enumerate(d02_rows):
    if r["est_game_t"] == "" or r["mode"] not in ("1x", "slow"):
        continue
    gt = float(r["est_game_t"])
    if not (20.0 <= gt <= 44.0):
        continue
    cap.set(cv2.CAP_PROP_POS_FRAMES, i)
    ok, im = cap.read()
    if not ok:
        continue
    patch = im[280:720, 1300:1450].astype(np.float32)
    # Golden bright flash: high R & G, bright mean
    gold = float(np.mean((patch[:, :, 2] > 180) & (patch[:, :, 1] > 150) & (patch[:, :, 2] - patch[:, :, 0] > 35)))
    if gold > 0.14:
        if not in_peak:
            in_peak = True
            peak_start = (i, gt, gold)
            peak_max = (i, gt, gold)
        elif gold > peak_max[2]:
            peak_max = (i, gt, gold)
    else:
        if in_peak:
            print(f"  FLASH start f={peak_start[0]} gt={peak_start[1]:.3f}s | peak f={peak_max[0]} gt={peak_max[1]:.3f}s gold={peak_max[2]:.3f} | end f={i} gt={gt:.3f}s")
            in_peak = False

# 5. Extract Run 50 Wave 3 Cloud Thieves (gt=108..146s) full board to see UN-SLOWED teleport & left-side flight!
r50_rows = list(csv.DictReader(open(os.path.join(OUT, "telemetry/run50_telemetry_v2.csv"), encoding="utf-8")))
cap50 = cv2.VideoCapture("tmp/cc/rec/run50.mp4")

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

f50 = find_near(r50_rows, [110, 112, 114, 116, 118, 120, 123, 126, 129, 132, 135, 138, 141, 144, 147, 150])
tiles = []
for fi in f50:
    cap50.set(cv2.CAP_PROP_POS_FRAMES, fi)
    ok, im = cap50.read()
    if not ok:
        continue
    im = cv2.resize(im, (520, 292), interpolation=cv2.INTER_AREA)
    cv2.rectangle(im, (0, 0), (520, 20), (0, 0, 0), -1)
    cv2.putText(im, f"run50 f={fi} gt={r50_rows[fi]['est_game_t']}s", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    tiles.append(im)
h, w = tiles[0].shape[:2]
canvas = np.zeros((4 * h, 4 * w, 3), dtype=np.uint8)
for k, im in enumerate(tiles):
    rr, cc = divmod(k, 4)
    canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
cv2.imwrite(os.path.join(P2, "run50_wave3_unslowed_110_150s.png"), canvas)
print("Saved run50_wave3_unslowed_110_150s.png")

cap.release()
cap50.release()
