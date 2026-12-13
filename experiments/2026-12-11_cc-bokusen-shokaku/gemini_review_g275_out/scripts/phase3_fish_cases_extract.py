"""Phase 3 Independent High-Resolution Fish Movement Case Extraction (strictly before reading HUMAN_RULINGS / g275/SPEC).
Extracts dense 0.35-0.6s frame sequences across diverse board geometries:
1. Run 50 (103..122s & 155..175s): (3,1) is Mountain '山'! Watch (4,3)->(4,2)->(3,2) fish behavior!
2. water8 (145..156.7s, every 0.35s): (3,2) is Wealth '財'! Watch (4,3)/(4,2) & (6,0) & (4,0) surfacing!
3. G01 (UNUSED 30fps HD, 102..122s & 144..161s): Multi-fish crowding & upper (6,0) fish!
4. C01 (UNUSED 30fps HD, 104..124s): Independent check of early Wave 2 fish & (3,1) surfacing!
"""
import csv
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
TELEM = os.path.join(OUT, "telemetry")
P3 = os.path.join(OUT, "phase3_fish")
os.makedirs(P3, exist_ok=True)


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


def make_sheet(vid, rows_meta, ts, box, out_path, cols=5, zoom=1.0, prefix=""):
    fs = find_near(rows_meta, ts)
    cap = cv2.VideoCapture(vid)
    tiles = []
    for fi in fs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        if not ok:
            continue
        x1, y1, x2, y2 = box
        sub = fr[y1:y2, x1:x2]
        if zoom != 1.0:
            sub = cv2.resize(sub, (int(sub.shape[1] * zoom), int(sub.shape[0] * zoom)),
                             interpolation=cv2.INTER_AREA if zoom < 1 else cv2.INTER_CUBIC)
        gt = rows_meta[fi]["est_game_t"]
        cv2.rectangle(sub, (0, 0), (sub.shape[1], 20), (0, 0, 0), -1)
        cv2.putText(sub, f"{prefix} f={fi} gt={gt}s", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(sub)
    cap.release()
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


# 1. Run 50: 103.5..118.0s (every 0.7s) & 152..168s (every 0.8s) zoomed on (3,0)..(7,5)
r50_rows = list(csv.DictReader(open(os.path.join(TELEM, "run50_telemetry_v2.csv"), encoding="utf-8")))
make_sheet("tmp/cc/rec/run50.mp4", r50_rows, np.arange(103.5, 118.0, 0.72), (255, 55, 595, 360),
           os.path.join(P3, "case1_run50_mountain31_103_118s.png"), cols=5, zoom=1.0, prefix="run50")

make_sheet("tmp/cc/rec/run50.mp4", r50_rows, np.arange(191.5, 206.0, 0.72), (255, 55, 595, 360),
           os.path.join(P3, "case2_run50_extrafish_191_206s.png"), cols=5, zoom=1.0, prefix="run50")

# 2. water8: 147.0..156.7s (every 0.48s) covering (3,0)..(8,4) — watch (3,2)='財', (4,3)/(4,2), (6,0), (4,0)!
w8_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/water8_telemetry_v2.csv", encoding="utf-8")))
make_sheet("tmp/cc/water8.mp4", w8_rows, np.arange(147.0, 156.7, 0.48), (240, 48, 690, 315),
           os.path.join(P3, "case3_water8_wealth32_147_156s.png"), cols=5, zoom=0.88, prefix="water8")

# 3. G01 (UNUSED 30fps HD): 103.0..121.0s (every 0.9s) AND 145.5..158.5s (every 0.65s)
g01_rows = list(csv.DictReader(open(os.path.join(TELEM, "G01_telemetry_v2.csv"), encoding="utf-8")))
make_sheet("tmp/cc/film/G01/battle.mp4", g01_rows, np.arange(103.0, 121.0, 0.90), (480, 110, 1220, 680),
           os.path.join(P3, "case4_G01_HD_103_121s.png"), cols=5, zoom=0.48, prefix="G01")

make_sheet("tmp/cc/film/G01/battle.mp4", g01_rows, np.arange(145.5, 158.6, 0.65), (480, 110, 1280, 640),
           os.path.join(P3, "case5_G01_HD_145_158s.png"), cols=5, zoom=0.46, prefix="G01")

# 4. C01 (UNUSED 30fps HD): 103.5..122.0s (every 0.92s)
c01_rows = list(csv.DictReader(open(os.path.join(TELEM, "C01_telemetry_v2.csv"), encoding="utf-8")))
make_sheet("tmp/cc/film/C01/battle.mp4", c01_rows, np.arange(103.5, 122.0, 0.92), (480, 110, 1220, 680),
           os.path.join(P3, "case6_C01_HD_103_122s.png"), cols=5, zoom=0.48, prefix="C01")
