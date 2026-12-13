"""Check (0,0) '財' at 21.5s, 61.5s, 101.5s, 141.5s across A01, B01, C01, G01, D02, E05, water8, run50
AND check where extra fish spawn in E05 (around 60..99s) and D02!
Also check Run 50 (0,5) '財' across all 8 prints."""
import csv
import json
import os
import subprocess
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
EV = os.path.join(OUT, "run50_evidence")
TELEM_DIR = os.path.join(OUT, "telemetry")

# First run video_analyzer_g275 on A01, B01, G01 if not already analyzed (takes ~3s each? Wait 30fps takes ~15s each; let's just sample directly from cuts.csv or bar!)
# Actually let's check what files are inside tmp/cc/film/A01, B01, G01!
for tr in ["A01", "B01", "C01", "G01", "D02", "E05"]:
    p = f"tmp/cc/film/{tr}/cuts.csv"
    if os.path.exists(p):
        lines = open(p, encoding="utf-8").readlines()
        print(f"{tr} cuts.csv: {len(lines)} lines, first 2: {[l.strip() for l in lines[:3]]}")

# Check yellow pixel presence of 餉事 on (0,0) at t_print + 1.5s in D02, E05, water8, run50
# AND check (0,5) in run50 at ALL 8 prints (t_print + 1.2s)!
r50_rows = list(csv.DictReader(open(os.path.join(TELEM_DIR, "run50_telemetry_v2.csv"), encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/rec/run50.mp4")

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
        if bi is not None:
            res.append(bi)
    return res

# Check (0,5) in run50 at t = 21.5, 61.5, 101.5, 141.5, 181.5, 221.5, 261.5, 301.5s
f_05 = find_near(r50_rows, [21.5, 61.5, 101.5, 141.5, 181.5, 221.5, 261.5, 301.5])
tiles = []
for idx, fi in enumerate(f_05):
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    ok, fr = cap.read()
    sub = fr[270:380, 75:210]
    sub = cv2.resize(sub, (270, 220), interpolation=cv2.INTER_CUBIC)
    cv2.rectangle(sub, (0, 0), (270, 20), (0, 0, 0), -1)
    cv2.putText(sub, f"P#{idx+1} f={fi} gt={r50_rows[fi]['est_game_t']}s", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    tiles.append(sub)
canvas = np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])])
cv2.imwrite(os.path.join(EV, "run50_0_5_all8prints.png"), canvas)
print("Saved run50_0_5_all8prints.png")
cap.release()

# Check D02 and E05 DP (cost) around 20s, 60s, 100s, 140s from tmp/cc/film/{tr}/last_run.json or cuts.csv!
for tr in ["D02", "E05", "G01", "A01", "B01", "C01"]:
    p = f"tmp/cc/film/{tr}/cuts.csv"
    if not os.path.exists(p):
        continue
    print(f"\n=== {tr} cuts.csv around prints ===")
    with open(p, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            # print columns once
            t_col = [k for k in row.keys() if "秒" in k or "t" in k.lower()][0]
            try:
                tv = float(row[t_col])
            except Exception:
                continue
            if any(abs(tv - pt) <= 8.0 for pt in [23, 63, 103, 143]):
                print(" ", dict(row))
