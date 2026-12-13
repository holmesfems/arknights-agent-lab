"""Phase 2: Run video_analyzer_g275 on birds, prebird1, slow8, chainfast1, H01
and generate overview contact sheets of right-column (x=9) and left-column (x=0) Cloud Thief motion."""
import csv
import os
import sys
import cv2
import numpy as np

sys.path.insert(0, "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out/scripts")
import video_analyzer_g275 as va

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
TELEM = os.path.join(OUT, "telemetry")
P2 = os.path.join(OUT, "phase2_flying")
os.makedirs(TELEM, exist_ok=True)
os.makedirs(P2, exist_ok=True)

targets = [
    ("birds", "tmp/cc/birds.mp4", ""),
    ("prebird1", "tmp/cc/prebird1.mp4", ""),
    ("slow8", "tmp/cc/slow8.mp4", ""),
    ("chainfast1", "tmp/cc/chainfast1.mp4", ""),
    ("H01", "tmp/cc/film/H01/battle.mp4", "tmp/cc/film/H01/battle.frames.csv"),
]

for name, vid, fcsv in targets:
    tcsv = os.path.join(TELEM, f"{name}_telemetry_v2.csv")
    if not os.path.exists(tcsv):
        va.analyze_video(name, vid, fcsv, TELEM)
    else:
        print(f"[{name}] already analyzed.")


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


def make_full_strip(name, vid, ts, out_path, cols=4):
    rows_meta = list(csv.DictReader(open(os.path.join(TELEM, f"{name}_telemetry_v2.csv"), encoding="utf-8")))
    fs = find_near(rows_meta, ts)
    cap = cv2.VideoCapture(vid)
    tiles = []
    for fi in fs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        if not ok:
            continue
        fr = cv2.resize(fr, (560, 315), interpolation=cv2.INTER_AREA)
        gt = rows_meta[fi]["est_game_t"]
        cv2.rectangle(fr, (0, 0), (560, 22), (0, 0, 0), -1)
        cv2.putText(fr, f"{name} f={fi} gt={gt}s", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(fr)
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


make_full_strip("birds", "tmp/cc/birds.mp4", [25, 30, 33, 35, 37, 39, 41, 43, 45, 48, 52, 56], os.path.join(P2, "birds_25_56s.png"))
make_full_strip("H01", "tmp/cc/film/H01/battle.mp4", [15, 22, 28, 32, 34, 36, 38, 40, 42, 44, 46, 48], os.path.join(P2, "H01_15_48s.png"))
make_full_strip("prebird1", "tmp/cc/prebird1.mp4", [25, 30, 33, 35, 37, 39, 41, 43, 45, 47, 50, 54], os.path.join(P2, "prebird1_25_54s.png"))
make_full_strip("slow8", "tmp/cc/slow8.mp4", [28, 32, 35, 38, 40, 42, 44, 46, 48, 50, 52, 55], os.path.join(P2, "slow8_28_55s.png"))
