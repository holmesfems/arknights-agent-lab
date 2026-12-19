"""Phase 1 deep-dive script:
1. Frame-by-frame zoom of (9,2) initial '兵' & Cloud Thieves in Run 50 (f=155..258) and D02 (18..45s).
2. Frame-by-frame zoom of '財' at (6,0) & (0,5), Tragodia cage, 餉事, and extra fish across Prints #4..#8 in Run 50.
3. Frame-by-frame zoom of Run 50 endgame (55/57 -> 56/57 -> 57/57 -> MISSION ACCOMPLISHED).
4. Cross-check run50.mp4.log against run50_telemetry_v2.csv to build complete event/DP/kill timeline.
"""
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


def make_sheet(cap, frames, box, out_path, cols=5, zoom=1.5, rows_meta=None, prefix="run50"):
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


# 1. Run 50: EVERY frame from f=162 to f=181 (gt=9.6..13.3s) zoomed tightly on (6,1)..(10,5)
make_sheet(cap, list(range(162, 182)), (480, 110, 780, 370),
           os.path.join(EV, "run50_bing_vanish_f162_181.png"), cols=5, zoom=1.2, rows_meta=rows)

# Also check f=244..285 (gt=19.8..27.5s) zoomed on right side to see Print #1 + Cloud Thief movement!
make_sheet(cap, [244, 246, 248, 250, 252, 254, 256, 258, 260, 262, 264, 266, 268, 270, 274, 278, 282, 286, 290, 296],
           (460, 55, 790, 380), os.path.join(EV, "run50_thieves_20_29s.png"), cols=5, zoom=1.0, rows_meta=rows)

# 2. Run 50: Wealth placement around s329_place_wealth (gt=148..165s) + Prints #5 (180s), #6 (220s), #7 (260s), #8 (300s)
# Find frames for target gt values
def find_frames_near(rows_meta, gt_list):
    res = []
    for t in gt_list:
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

# Wealth placement + Print #5 (180s)
f_wealth_p5 = find_frames_near(rows, [152.0, 153.5, 155.0, 158.0, 162.0, 178.0, 179.5, 180.2, 180.7, 181.2, 181.8, 182.5, 183.5, 185.0, 187.0])
make_sheet(cap, f_wealth_p5, (280, 45, 720, 310),
           os.path.join(EV, "run50_wealth_p5_152_187s.png"), cols=5, zoom=0.95, rows_meta=rows)

# Prints #6 (220s), #7 (260s), #8 (300s) zoomed on (3,0)..(8,3)
f_p678 = find_frames_near(rows, [
    219.0, 220.2, 221.0, 222.0, 224.0,
    259.0, 260.2, 261.0, 262.0, 264.0,
    299.0, 300.1, 301.0, 302.0, 304.0,
])
make_sheet(cap, f_p678, (250, 45, 720, 310),
           os.path.join(EV, "run50_wealth_p678_219_304s.png"), cols=5, zoom=0.95, rows_meta=rows)

# 3. Left column (0,0)..(2,5) around Print #1 (20s), #2 (60s), #3 (100s), #8 (300s) to track 餉事 from (0,5)!
f_left = find_frames_near(rows, [
    19.8, 21.0, 22.0, 24.0, 26.0,
    299.5, 301.0, 302.0, 303.5, 305.5,
    307.0, 308.5, 310.0, 310.5, 311.5,
])
make_sheet(cap, f_left, (70, 50, 330, 385),
           os.path.join(EV, "run50_left_xiangshi_check.png"), cols=5, zoom=1.0, rows_meta=rows)

# 4. Endgame 55->56->57->Victory frame-by-frame (f=1872..1898)
make_sheet(cap, [1872, 1874, 1875, 1877, 1879, 1881, 1883, 1885, 1887, 1889, 1890, 1891, 1892, 1893, 1894, 1895, 1896, 1898, 1901, 1903],
           (250, 40, 770, 380), os.path.join(EV, "run50_victory_f1872_1903.png"), cols=5, zoom=0.75, rows_meta=rows)

cap.release()

# 5. D02 (30fps HD) 19..44s on right column (x=8..10) to see what happens to (9,2) '兵' & Cloud Thieves when NOT attacked early!
d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
cap2 = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
d02_f = find_frames_near(d02_rows, [19.5, 20.1, 21.5, 23.0, 25.0, 27.0, 29.0, 30.5, 32.0, 34.0, 36.0, 38.0, 40.0, 41.5, 42.8, 43.5])
make_sheet(cap2, d02_f, (960, 110, 1580, 760),
           os.path.join(EV, "D02_HD_bing_thieves_19_44s.png"), cols=4, zoom=0.62, rows_meta=d02_rows, prefix="D02")
cap2.release()

# 6. Summarize run50.mp4.log changes (deploy_left, enemies, big cost drops/gains) mapped to est_game_t!
log_entries = [json.loads(line) for line in open("tmp/cc/rec/run50.mp4.log", encoding="utf-8") if line.strip()]
print("\n=== RUN50 LOG STATE CHANGES (mapped to est_game_t) ===")
prev = None
for e in log_entries:
    if e.get("scene") not in ("battle_running", "battle_paused"):
        continue
    fi = min(len(rows) - 1, int(round(e["t"] * 4.0)))
    gt = rows[fi]["est_game_t"]
    en = e["enemies"][0]
    dl = e["deploy_left"]
    co = e["cost"]
    if prev is None or en != prev[0] or dl != prev[1] or abs(co - prev[2]) >= 8:
        print(f"  vt={e['t']:6.2f}s f={fi:4d} gt={str(gt):>7s}s | enemies={en:2d}/57 | deploy_left={dl} | cost={co:3d} | {e['scene']}")
    prev = (en, dl, co)
