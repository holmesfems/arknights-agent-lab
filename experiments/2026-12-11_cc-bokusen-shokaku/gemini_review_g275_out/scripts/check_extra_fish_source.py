"""Trace extra fish spawns after 餉事 spawns/goals in E05 (60..96s), water8 (100..120s), D02 (140..156s), and Run 50 (180..198s, 220..238s)."""
import csv
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
EV = os.path.join(OUT, "run50_evidence")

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

def make_sheet(cap, frames, box, out_path, cols=4, zoom=0.65, rows_meta=None, prefix=""):
    x1, y1, x2, y2 = box
    tiles = []
    for fi in frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        if not ok:
            continue
        sub = fr[y1:y2, x1:x2]
        if zoom != 1.0:
            sub = cv2.resize(sub, (int(sub.shape[1] * zoom), int(sub.shape[0] * zoom)), interpolation=cv2.INTER_CUBIC)
        r = rows_meta[fi] if rows_meta and fi < len(rows_meta) else {}
        gt = r.get("est_game_t", "")
        lbl = f"{prefix} f={fi} gt={gt}s"
        cv2.rectangle(sub, (0, 0), (sub.shape[1], 20), (0, 0, 0), -1)
        cv2.putText(sub, lbl, (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(sub)
    h, w = tiles[0].shape[:2]
    rcnt = (len(tiles) + cols - 1) // cols
    canvas = np.zeros((rcnt * h, cols * w, 3), dtype=np.uint8)
    for k, im in enumerate(tiles):
        rr, cc = divmod(k, cols)
        canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
    cv2.imwrite(out_path, canvas)
    print(f"Saved {out_path}")

# E05: watch ALL fish & red boxes from 62s to 98s (after 餉事 spawns at 60.9s and goals at ~67s!)
e05_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/E05_telemetry_v2.csv", encoding="utf-8")))
cap_e05 = cv2.VideoCapture("tmp/cc/film/E05/battle.mp4")
f_e05 = find_near(e05_rows, [65.5, 67.0, 68.5, 70.0, 72.0, 75.0, 78.0, 81.0, 84.0, 87.0, 91.0, 95.0])
make_sheet(cap_e05, f_e05, (150, 80, 1550, 720), os.path.join(EV, "E05_HD_extra_fish_65_95s.png"),
           cols=4, zoom=0.38, rows_meta=e05_rows, prefix="E05")
cap_e05.release()

# D02: compare SAME 65..95s window (where NO 餉事 spawned at 60s!) to spot the exact extra fish in E05!
d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
cap_d02 = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
f_d02 = find_near(d02_rows, [65.5, 67.0, 68.5, 70.0, 72.0, 75.0, 78.0, 81.0, 84.0, 87.0, 91.0, 95.0])
make_sheet(cap_d02, f_d02, (150, 80, 1550, 720), os.path.join(EV, "D02_HD_control_65_95s.png"),
           cols=4, zoom=0.38, rows_meta=d02_rows, prefix="D02")
cap_d02.release()

# Run 50: watch full top-right (4,0)..(10,3) around 182..196s and 222..236s for extra fish!
r50_rows = list(csv.DictReader(open(os.path.join(OUT, "telemetry/run50_telemetry_v2.csv"), encoding="utf-8")))
cap_r50 = cv2.VideoCapture("tmp/cc/rec/run50.mp4")
f_r50 = find_near(r50_rows, [184, 186.5, 188, 190, 192, 195, 224, 226.5, 228, 230, 232, 235])
make_sheet(cap_r50, f_r50, (250, 40, 790, 270), os.path.join(EV, "run50_extra_fish_p5_p6.png"),
           cols=4, zoom=0.95, rows_meta=r50_rows, prefix="run50")
cap_r50.release()
