"""Catch the EXACT frame (9,2) initial '兵' disappears in Run 50 (f=315..338)
and check for extra fish spawns after Print #1 (20s, from (0,0)), Print #5 (180s, from (6,0)), Print #6 (220s, from (6,0)).
Also check D02 (0,0) after Print #1 (20s) and Print #2 (60s) to see what (0,0) '財' spawns!"""
import csv
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
EV = os.path.join(OUT, "run50_evidence")

rows = list(csv.DictReader(open(os.path.join(OUT, "telemetry/run50_telemetry_v2.csv"), encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/rec/run50.mp4")

def make_sheet(cap, frames, box, out_path, cols=6, zoom=1.8, rows_meta=None, prefix="run50"):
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

# 1. Run 50 f=315..338 (gt=33.95..38.2s) super-zoom on (9,2) and right column!
make_sheet(cap, list(range(315, 339)), (590, 125, 765, 315),
           os.path.join(EV, "run50_bing_9_2_micro_f315_338.png"), cols=6, zoom=2.0, rows_meta=rows)

# 2. Check (0,0) '財' in Run 50 after Print #1 (20..28s, f=244..285) before knife extracts it at ~27s!
make_sheet(cap, [244, 246, 248, 250, 252, 254, 256, 258, 260, 264, 268, 272],
           (75, 45, 420, 195), os.path.join(EV, "run50_p1_0_0_wealth_20_27s.png"), cols=4, zoom=1.3, rows_meta=rows)

# 3. Check Run 50 top row (3,0)..(8,1) after Print #5 (182..193s) and Print #6 (222..233s) for any extra fish / 餉事 path!
p5_after = [fi for fi in range(1096, 1142, 3) if rows[fi]["mode"] in ("1x", "slow")][:12]
make_sheet(cap, p5_after, (230, 35, 650, 175),
           os.path.join(EV, "run50_p5_after_182_193s.png"), cols=4, zoom=1.2, rows_meta=rows)

p6_after = [fi for fi in range(1380, 1425, 3) if rows[fi]["mode"] in ("1x", "slow")][:12]
make_sheet(cap, p6_after, (230, 35, 650, 175),
           os.path.join(EV, "run50_p6_after_222_233s.png"), cols=4, zoom=1.2, rows_meta=rows)

cap.release()

# 4. Also check D02 (0,0) '財' at Print #1 (20..27s) and Print #2 (60..67s) in 30fps HD!
d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
cap2 = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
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

f_d02_w = find_near(d02_rows, [20.5, 21.5, 22.5, 24.0, 26.0, 28.0, 60.5, 61.5, 62.5, 64.0, 66.0, 68.0])
make_sheet(cap2, f_d02_w, (150, 90, 900, 360),
           os.path.join(EV, "D02_HD_0_0_wealth_p1_p2.png"), cols=4, zoom=0.65, rows_meta=d02_rows, prefix="D02")
cap2.release()
