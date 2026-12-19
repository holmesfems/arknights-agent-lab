"""Deep Phase 1 visual extraction for Run 50 (initial 兵, Cloud Thieves, 財/cage, extra enemies, 57/57 victory)
and HD 30fps cross-check of initial 兵 in D02."""
import csv
import json
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
EV = os.path.join(OUT, "run50_evidence")
os.makedirs(EV, exist_ok=True)

rows = list(csv.DictReader(open(os.path.join(OUT, "telemetry/run50_telemetry_v2.csv"), encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/rec/run50.mp4")


def make_crop_sheet(cap, frames, crop_box, out_path, cols=4, zoom=1.5, rows_meta=None, prefix="run50"):
    x1, y1, x2, y2 = crop_box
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
        bp = r.get("bar_px", "")
        lbl = f"{prefix} f={fi} gt={gt}s [{md}]"
        cv2.rectangle(sub, (0, 0), (sub.shape[1], 22), (0, 0, 0), -1)
        cv2.putText(sub, lbl, (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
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
    print(f"Saved {out_path} ({len(tiles)} tiles, {canvas.shape[1]}x{canvas.shape[0]})")


# 1. Right side (x=460..790, y=55..385 in 800x450) during 0..25s: watch initial '兵' at (9,2) and Cloud Thieves!
# Select non-paused frames + key transitions from f=38 to f=258
active_open = [38, 66, 70, 72, 74, 76, 78, 80, 82, 84, 88, 92, 96, 100, 114, 146, 150, 154, 158, 162, 166, 170, 174, 178, 184, 190, 206, 212, 220, 232, 240, 246]
make_crop_sheet(cap, active_open, (480, 55, 790, 380), os.path.join(EV, "run50_bing_thieves_0_20s.png"),
                cols=4, zoom=1.1, rows_meta=rows)

# 2. Where do the 操戈 / right-column enemies come from? Check 20..100s on right side + full board
mid_frames = [254, 270, 290, 308, 327, 355, 377, 395, 430, 464, 474, 500, 546, 590, 633, 643]
make_crop_sheet(cap, mid_frames, (60, 40, 790, 390), os.path.join(EV, "run50_mid1_22_103s.png"),
                cols=4, zoom=0.72, rows_meta=rows)

# 3. 105..205s: look at wealth placement, cage, prints #4/#5, right column accumulation
mid2_frames = [668, 699, 708, 741, 772, 810, 842, 852, 890, 930, 975, 1010, 1045, 1088, 1098, 1140, 1185, 1220, 1236, 1271]
make_crop_sheet(cap, mid2_frames, (60, 40, 790, 390), os.path.join(EV, "run50_mid2_107_210s.png"),
                cols=4, zoom=0.72, rows_meta=rows)

# 4. 210..312s: Prints #6/#7/#8, remaining enemies, 57/57 victory
late_frames = [1310, 1345, 1371, 1381, 1414, 1443, 1490, 1530, 1565, 1575, 1608, 1646, 1670, 1714, 1736, 1797, 1807, 1872, 1891, 1892]
make_crop_sheet(cap, late_frames, (60, 40, 790, 390), os.path.join(EV, "run50_late_215_311s.png"),
                cols=4, zoom=0.72, rows_meta=rows)

# 5. Full-res save of f=1891, f=1892 (57/57), f=1896 (MISSION ACCOMPLISHED), plus right-bottom zoom
for fi in [1875, 1891, 1892, 1896]:
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    ok, fr = cap.read()
    if ok:
        r = rows[fi]
        cv2.putText(fr, f"run50 f={fi} gt={r['est_game_t']}s [{r['mode']}]", (8, 442),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2, cv2.LINE_AA)
        cv2.imwrite(os.path.join(EV, f"run50_full_f{fi:04d}.png"), fr)

cap.release()

# 6. Cross-check D02 (30fps 1600x900 HD!) on initial '兵' at (9,2) and Cloud Thieves!
d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
cap2 = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
# Find D02 frames near gt=0.5, 2, 4, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 20, 22s
targets = [0.5, 2.0, 4.0, 6.0, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 15.5, 16.5, 18.0, 20.5]
d02_frames = []
for t in targets:
    best_i = None
    best_d = 999.0
    for i, r in enumerate(d02_rows):
        if r["est_game_t"] != "":
            d = abs(float(r["est_game_t"]) - t)
            if d < best_d:
                best_d = d
                best_i = i
    if best_i is not None:
        d02_frames.append(best_i)
make_crop_sheet(cap2, d02_frames, (960, 110, 1580, 760), os.path.join(EV, "D02_HD_bing_thieves_0_21s.png"),
                cols=4, zoom=0.65, rows_meta=d02_rows, prefix="D02")
cap2.release()
