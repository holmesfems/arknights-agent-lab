"""Phase 3 prep + Phase 2 Wave 3 theft duration check:
1. Print official fish routes (20, 21, 22, 32, 33) from jp-stage.json.
2. Measure exact golden-tablet start & '兵' disappearance time for Wave 3 Cloud Thieves on (9,4) and (9,5) in D02 (30fps HD).
3. Run video_analyzer_g275 on unused 30fps HD recordings G01, C01, B01, F01 (for independent Phase 3 fish extraction!).
"""
import csv
import json
import os
import sys
import cv2
import numpy as np

sys.path.insert(0, "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/scripts")
import video_analyzer_g275 as va

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
TELEM = os.path.join(OUT, "telemetry")
P3 = os.path.join(OUT, "phase3_fish")
os.makedirs(P3, exist_ok=True)

# 1. Print official fish routes from jp-stage.json (converted to screen (x,y)=(col-1, 6-row))
stage = json.load(open("tmp/cc/jp-stage.json", encoding="utf-8"))
print("=== OFFICIAL FISH ROUTES (enemy_10168_tjgly) IN (x, y) SCREEN COORDS ===")
for rid in [20, 21, 22, 32, 33]:
    rt = stage["routes"][rid]
    sp = (rt["startPosition"]["col"] - 1, 6 - rt["startPosition"]["row"])
    ep = (rt["endPosition"]["col"] - 1, 6 - rt["endPosition"]["row"])
    cps = []
    for cp in rt["checkpoints"]:
        if cp["type"] == "MOVE":
            cps.append(f"({cp['position']['col']-1},{6-cp['position']['row']})")
        elif cp["type"] == "WAIT_FOR_SECONDS":
            cps.append(f"WAIT({cp['time']}s)")
        else:
            cps.append(f"{cp['type']}({cp['position']['col']-1},{6-cp['position']['row']})")
    print(f"  Route {rid}: start={sp} -> {' -> '.join(cps)} -> end={ep}")

# 2. Measure exact character theft channeling duration in D02 Wave 3 (111.0..118.5s)
d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
# Save fine-grained strip on (9,4) and (9,5) from 111.5s to 118.5s every 0.5s
ts = np.arange(111.5, 118.6, 0.5)
tiles = []
for t in ts:
    bi = min((i for i, r in enumerate(d02_rows) if r["est_game_t"] != "" and r["mode"] in ("1x", "slow")),
             key=lambda i: abs(float(d02_rows[i]["est_game_t"]) - t))
    cap.set(cv2.CAP_PROP_POS_FRAMES, bi)
    _, im = cap.read()
    sub = im[420:720, 1270:1510]
    cv2.rectangle(sub, (0, 0), (sub.shape[1], 22), (0, 0, 0), -1)
    cv2.putText(sub, f"D02 f={bi} gt={d02_rows[bi]['est_game_t']}s", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    tiles.append(sub)
cap.release()
h, w = tiles[0].shape[:2]
cols = 5
rcnt = (len(tiles) + cols - 1) // cols
canvas = np.zeros((rcnt * h, cols * w, 3), dtype=np.uint8)
for k, im in enumerate(tiles):
    rr, cc = divmod(k, cols)
    canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
cv2.imwrite(os.path.join(OUT, "phase2_flying/D02_HD_theft_duration_111_118s.png"), canvas)
print("Saved D02_HD_theft_duration_111_118s.png")

# 3. Analyze unused 30fps HD videos G01, C01, B01, F01 for Phase 3 independent fish extraction
for tr in ["G01", "C01", "B01", "F01"]:
    tcsv = os.path.join(TELEM, f"{tr}_telemetry_v2.csv")
    if not os.path.exists(tcsv):
        va.analyze_video(tr, f"tmp/cc/film/{tr}/battle.mp4", f"tmp/cc/film/{tr}/battle.frames.csv", TELEM)
    else:
        print(f"[{tr}] already analyzed.")
