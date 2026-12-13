"""Cross-video verification for Phase 1:
1. Check (0,0) '財' at 20s, 60s, 100s, 140s in D02, E05, water8 (does 餉事 or extra fish spawn? What about Command Center / Wang / SilverAsh?).
2. Check D02 Wave 3 Cloud Thieves (t=100..125s) stealing '兵' from (9,4) and (9,5) in 30fps HD!
3. Check Run 50 Wave 3 Cloud Thieves (t=100..145s) on x=9 and left side x=0!
4. Check ALL 8 prints in Run 50 for (9,2) '兵' persistence and 操戈 spawns.
5. Check exact operator deploy/skill/retreat times in Run 50 by mapping run.json + run50.mp4.log + frames.
"""
import csv
import json
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
EV = os.path.join(OUT, "run50_evidence")
os.makedirs(EV, exist_ok=True)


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


def make_sheet(cap, frames, box, out_path, cols=4, zoom=1.0, rows_meta=None, prefix=""):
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
        md = r.get("mode", "")
        lbl = f"{prefix} f={fi} gt={gt}s [{md}]"
        cv2.rectangle(sub, (0, 0), (sub.shape[1], 20), (0, 0, 0), -1)
        cv2.putText(sub, lbl, (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(sub)
    if not tiles:
        return
    h, w = tiles[0].shape[:2]
    rcnt = (len(tiles) + cols - 1) // cols
    canvas = np.zeros((rcnt * h, cols * w, 3), dtype=np.uint8)
    for k, im in enumerate(tiles):
        rr, cc = divmod(k, cols)
        canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
    cv2.imwrite(out_path, canvas)
    print(f"Saved {out_path} ({len(tiles)} tiles)")


# 1. D02: check (0,0) '財' at Print #3 (100s) and Print #4 (140s), AND check E05 at Print #2 (60s) and Print #3 (100s)
d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
cap_d02 = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")

f_d02_w34 = find_near(d02_rows, [99.5, 100.5, 101.5, 102.5, 104.0, 106.0, 139.5, 140.5, 141.5, 142.5, 144.0, 146.0])
make_sheet(cap_d02, f_d02_w34, (150, 90, 900, 360), os.path.join(EV, "D02_HD_0_0_wealth_p3_p4.png"),
           cols=4, zoom=0.65, rows_meta=d02_rows, prefix="D02")

# D02 Wave 3 Cloud Thieves (t=100..122s) stealing '兵' on (9,4) and (9,5)
f_d02_w3 = find_near(d02_rows, [100.5, 102.5, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0, 110.0, 112.0, 115.0, 118.0])
make_sheet(cap_d02, f_d02_w3, (980, 120, 1580, 760), os.path.join(EV, "D02_HD_wave3_thieves_steal_bing.png"),
           cols=4, zoom=0.60, rows_meta=d02_rows, prefix="D02")
cap_d02.release()

# 2. E05: check (0,0)-(3,0) around 60..105s (when Command Center is retreated and extra fish appears!)
e05_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/E05_telemetry_v2.csv", encoding="utf-8")))
cap_e05 = cv2.VideoCapture("tmp/cc/film/E05/battle.mp4")
f_e05 = find_near(e05_rows, [59.5, 61.5, 63.0, 65.0, 88.0, 92.0, 95.0, 97.0, 98.5, 100.5, 102.0, 104.0])
make_sheet(cap_e05, f_e05, (150, 90, 900, 360), os.path.join(EV, "E05_HD_0_0_wealth_and_fish.png"),
           cols=4, zoom=0.65, rows_meta=e05_rows, prefix="E05")
cap_e05.release()

# 3. Check D02 (0,0)-(3,0) at 19..24s frame-by-frame (every 0.3s) to see if 餉事 spawned on (0,0) and died or didn't spawn!
cap_d02 = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
f_d02_20 = find_near(d02_rows, [19.8, 20.1, 20.5, 20.9, 21.3, 21.7, 22.1, 22.5, 23.0, 23.5, 24.5, 25.5])
make_sheet(cap_d02, f_d02_20, (150, 90, 880, 340), os.path.join(EV, "D02_HD_0_0_p1_micro.png"),
           cols=4, zoom=0.65, rows_meta=d02_rows, prefix="D02")
cap_d02.release()

# 4. Run 50: check Wave 3 Cloud Thieves (t=100..150s) on right side AND left side x=0 (where do they go? Do they steal anything?)
r50_rows = list(csv.DictReader(open(os.path.join(OUT, "telemetry/run50_telemetry_v2.csv"), encoding="utf-8")))
cap_r50 = cv2.VideoCapture("tmp/cc/rec/run50.mp4")
f_r50_w3 = find_near(r50_rows, [101, 103, 106, 110, 114, 118, 122, 126, 130, 134, 138, 141])
make_sheet(cap_r50, f_r50_w3, (60, 45, 790, 385), os.path.join(EV, "run50_wave3_thieves_101_141s.png"),
           cols=4, zoom=0.72, rows_meta=r50_rows, prefix="run50")

# Also check Run 50 (0,0)-(3,0) at 60..68s and 100..108s and 140..148s!
f_r50_top = find_near(r50_rows, [21.0, 22.5, 61.0, 62.5, 101.0, 102.5, 141.0, 142.5])
make_sheet(cap_r50, f_r50_top, (70, 40, 460, 220), os.path.join(EV, "run50_topleft_p1234.png"),
           cols=4, zoom=1.1, rows_meta=r50_rows, prefix="run50")
cap_r50.release()
