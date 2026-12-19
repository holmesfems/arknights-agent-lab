"""Investigate WHY (0,0) '財' spawned 餉事 in E05@60s and D02@140s, but NOT in D02@20/60/100s, E05@100s, run50@20s!
Hypothesis check:
- Does (0,0) '財' spawn EITHER 餉事 OR extra fish? (Or is there a CC contract on '財'?)
- Check (0,0) and (0,5) in D02, E05, water8, run50 at EVERY print (20, 60, 100, 140s) + check DP changes + check ALL enemies on (0,0)..(4,0)!
"""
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
        lbl = f"{prefix} f={fi} gt={gt}s"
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


# Check D02 (0,0)..(4,0) at 60..70s and 100..110s, AND E05 at 20..28s and 100..107s, AND water8 at 20/60/100/140s!
e05_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/E05_telemetry_v2.csv", encoding="utf-8")))
cap_e05 = cv2.VideoCapture("tmp/cc/film/E05/battle.mp4")
f_e05_p1 = find_near(e05_rows, [20.5, 21.5, 22.5, 24.0, 26.0, 28.0, 99.8, 100.8, 101.8, 103.0, 105.0, 107.0])
make_sheet(cap_e05, f_e05_p1, (150, 90, 950, 360), os.path.join(EV, "E05_HD_0_0_p1_and_p3.png"),
           cols=4, zoom=0.60, rows_meta=e05_rows, prefix="E05")
cap_e05.release()

w8_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/water8_telemetry_v2.csv", encoding="utf-8")))
cap_w8 = cv2.VideoCapture("tmp/cc/water8.mp4")
f_w8 = find_near(w8_rows, [21.5, 23.0, 25.0, 61.5, 63.0, 65.0, 101.5, 103.0, 105.0, 141.5, 143.0, 145.0])
make_sheet(cap_w8, f_w8, (75, 45, 475, 200), os.path.join(EV, "water8_0_0_p1234.png"),
           cols=3, zoom=1.0, rows_meta=w8_rows, prefix="water8")
cap_w8.release()

# Also check D02 (0,0)..(4,0) at 60..70s every 0.8s and 100..110s every 0.8s!
d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
cap_d02 = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
f_d02_60 = find_near(d02_rows, [60.8, 61.6, 62.4, 63.2, 64.0, 65.0, 100.8, 101.6, 102.4, 103.2, 104.5, 106.0])
make_sheet(cap_d02, f_d02_60, (150, 90, 950, 360), os.path.join(EV, "D02_HD_0_0_p2_p3_micro.png"),
           cols=4, zoom=0.60, rows_meta=d02_rows, prefix="D02")
cap_d02.release()
