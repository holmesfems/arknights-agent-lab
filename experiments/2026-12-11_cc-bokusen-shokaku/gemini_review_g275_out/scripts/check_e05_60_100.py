"""Check E05 59.5..62.5s and 99.5..103.5s in 30fps HD to explain why (0,0) spawned 餉事 at 60s and NOT at 100s!
Also check G01 at 20/60/100/140s!"""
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

def make_sheet(cap, frames, box, out_path, cols=4, zoom=0.8, rows_meta=None, prefix=""):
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

e05_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/E05_telemetry_v2.csv", encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/film/E05/battle.mp4")

f60 = find_near(e05_rows, [59.5, 60.0, 60.3, 60.6, 60.9, 61.2, 61.6, 62.2])
make_sheet(cap, f60, (140, 80, 720, 280), os.path.join(EV, "E05_HD_p2_60s_micro.png"), cols=4, zoom=0.85, rows_meta=e05_rows, prefix="E05")

f100 = find_near(e05_rows, [99.5, 100.0, 100.3, 100.6, 100.9, 101.2, 101.6, 102.2])
make_sheet(cap, f100, (140, 80, 720, 280), os.path.join(EV, "E05_HD_p3_100s_micro.png"), cols=4, zoom=0.85, rows_meta=e05_rows, prefix="E05")
cap.release()
