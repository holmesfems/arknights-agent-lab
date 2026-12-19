"""Phase 3 Independent Fish (浪裏玄跳) Movement Extraction from UNUSED / Diverse Videos:
1. Run 50: (3,1) is Mountain '山' from 14s..311s! Watch Route 20/33 fish (10..40s, 45..70s, 80..115s, 192..210s) on (4,3)-(4,2)-(3,2)!
2. G01 (unused 30fps HD): Watch early/mid/late fish on central grid (4,3)-(4,2)-(3,2)-(3,1) & upper (6,0) (15..45s, 55..85s, 100..160s)!
3. B01 (unused 30fps HD, swapped Magallan/Mantra): Watch fish on central grid (15..92s)!
4. water8 (8fps): Watch fish when (3,2) has '財' placed on it (130..156.7s) -> multiple fish + surfacing at (4,0)!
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
            sub = cv2.resize(sub, (int(sub.shape[1] * zoom), int(sub.shape[0] * zoom)), interpolation=cv2.INTER_AREA if zoom < 1 else cv2.INTER_CUBIC)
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


# 1. Run 50 (800x450): Central char grid (3,1)-(3,2)-(4,2)-(4,3)-(5,3) where (3,1)=山!
# Fish spawns: t=8s (route 20, bottom), t=15s (route 33, bottom), t=40s (route 20), t=75.5s (route 21), plus extra fish ~192s!
r50_rows = list(csv.DictReader(open(os.path.join(TELEM, "run50_telemetry_v2.csv"), encoding="utf-8")))
# Case R50-A: t=14..32s (1st & 2nd bottom fish entering (4,3)-(4,2)-(3,2) while (3,1)=山!)
make_sheet("tmp/cc/rec/run50.mp4", r50_rows, np.arange(14.0, 33.5, 1.0), (240, 80, 620, 355),
           os.path.join(P3, "run50_fish_A_14_33s.png"), cols=5, zoom=1.0, prefix="run50")

# Case R50-B: t=45..65s (Route 20 fish at t=40s entering (4,3)-(4,2)-(3,2) with (3,1)=山!)
make_sheet("tmp/cc/rec/run50.mp4", r50_rows, np.arange(46.0, 65.5, 1.0), (240, 80, 620, 355),
           os.path.join(P3, "run50_fish_B_46_65s.png"), cols=5, zoom=1.0, prefix="run50")

# Case R50-C: t=80..108s (Route 21 fish at t=75.5s + upper fish t=58s/83s entering central grid with (3,1)=山!)
make_sheet("tmp/cc/rec/run50.mp4", r50_rows, np.arange(80.0, 108.5, 1.5), (240, 45, 650, 355),
           os.path.join(P3, "run50_fish_C_80_108s.png"), cols=5, zoom=0.95, prefix="run50")

# 2. G01 (unused 30fps HD 1600x900!):
g01_rows = list(csv.DictReader(open(os.path.join(TELEM, "G01_telemetry_v2.csv"), encoding="utf-8")))
# Case G01-A: Early fish (14..36s) on central grid (3,1)-(3,2)-(4,2)-(4,3) (ALL 4 empty!)
make_sheet("tmp/cc/film/G01/battle.mp4", g01_rows, np.arange(14.5, 34.0, 1.0), (480, 140, 1180, 690),
           os.path.join(P3, "G01_HD_fish_A_14_34s.png"), cols=5, zoom=0.52, prefix="G01")

# Case G01-B: Mid-late fish (48..76s) on central grid + upper lane (6,0) empty!
make_sheet("tmp/cc/film/G01/battle.mp4", g01_rows, np.arange(48.0, 77.0, 1.5), (480, 140, 1280, 690),
           os.path.join(P3, "G01_HD_fish_B_48_77s.png"), cols=5, zoom=0.46, prefix="G01")

# Case G01-C: Late fish (125..160s) with (6,0)=山 -> mountain loss -> multi-fish crowding & surfacing!
make_sheet("tmp/cc/film/G01/battle.mp4", g01_rows, np.arange(126.0, 160.5, 1.8), (450, 130, 1320, 690),
           os.path.join(P3, "G01_HD_fish_C_126_160s.png"), cols=5, zoom=0.44, prefix="G01")

# 3. water8 (800x450): Late fish (132..156.5s) when (3,2) has '財' placed on it!
w8_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/water8_telemetry_v2.csv", encoding="utf-8")))
make_sheet("tmp/cc/water8.mp4", w8_rows, np.arange(133.0, 156.6, 1.2), (220, 50, 690, 355),
           os.path.join(P3, "water8_fish_late_133_156s.png"), cols=5, zoom=0.85, prefix="water8")
