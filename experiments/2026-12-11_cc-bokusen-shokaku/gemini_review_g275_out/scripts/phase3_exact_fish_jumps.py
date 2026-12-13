"""Phase 3 Exact Frame-by-Frame Verification of Fish Jumps (Backward Move, Oscillation, Crowding Surfacing)
Strictly BEFORE reading HUMAN_RULINGS.md / g275/RULINGS.md / g275/SPEC.md."""
import csv
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
TELEM = os.path.join(OUT, "telemetry")
P3 = os.path.join(OUT, "phase3_fish")

world_pts = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 6.0], [0.0, 6.0]], dtype=np.float32)
img_pts_1600 = np.array([[317.0, 173.0], [1283.0, 173.0], [1402.0, 709.0], [198.0, 709.0]], dtype=np.float32)
H_1600 = cv2.getPerspectiveTransform(world_pts, img_pts_1600)
H_800 = cv2.getPerspectiveTransform(world_pts, img_pts_1600 * 0.5)

mark_4 = [(3, 1), (3, 2), (4, 2), (4, 3), (5, 3)]


def draw_labels(im, H):
    out = im.copy()
    for tx, ty in mark_4:
        pts = np.array([[[tx, ty], [tx + 1, ty], [tx + 1, ty + 1], [tx, ty + 1]]], dtype=np.float32)
        poly = cv2.perspectiveTransform(pts, H)[0].astype(np.int32)
        cv2.polylines(out, [poly], True, (0, 220, 220), 1)
        c = cv2.perspectiveTransform(np.array([[[tx + 0.08, ty + 0.90]]], dtype=np.float32), H)[0, 0]
        cv2.putText(out, f"{tx},{ty}", (int(c[0]), int(c[1])), cv2.FONT_HERSHEY_SIMPLEX,
                    0.42 if H is H_1600 else 0.34, (0, 255, 255), 1, cv2.LINE_AA)
    return out


def make_strip(vid, rows_meta, frames, box, H, out_path, cols=5, zoom=1.4, prefix=""):
    cap = cv2.VideoCapture(vid)
    tiles = []
    for fi in frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        if not ok:
            continue
        fr = draw_labels(fr, H)
        x1, y1, x2, y2 = box
        sub = fr[y1:y2, x1:x2]
        if zoom != 1.0:
            sub = cv2.resize(sub, (int(sub.shape[1] * zoom), int(sub.shape[0] * zoom)),
                             interpolation=cv2.INTER_AREA if zoom < 1 else cv2.INTER_CUBIC)
        r = rows_meta[fi]
        lbl = f"{prefix} f={fi} vt={r['vid_t']} gt={r['est_game_t']}s [{r['mode']}]"
        cv2.rectangle(sub, (0, 0), (sub.shape[1], 19), (0, 0, 0), -1)
        cv2.putText(sub, lbl, (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(sub)
    cap.release()
    h, w = tiles[0].shape[:2]
    rcnt = (len(tiles) + cols - 1) // cols
    canvas = np.zeros((rcnt * h, cols * w, 3), dtype=np.uint8)
    for k, im in enumerate(tiles):
        rr, cc = divmod(k, cols)
        canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
    cv2.imwrite(out_path, canvas)
    print(f"Saved {out_path} ({len(tiles)} tiles)")


# 1. water8 EVERY SINGLE FRAME f=1982..2001 (20 frames) zoomed on (3,1)-(5,3)
w8_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/water8_telemetry_v2.csv", encoding="utf-8")))
make_strip("tmp/cc/water8.mp4", w8_rows, list(range(1982, 2002)), (250, 115, 480, 285), H_800,
           os.path.join(P3, "exact_water8_backtrack_f1982_2001.png"), cols=5, zoom=1.45, prefix="w8")

# Also water8 EVERY SINGLE FRAME f=1943..1962 (20 frames) to verify (4,3) -> (4,2) -> (3,2) transition!
make_strip("tmp/cc/water8.mp4", w8_rows, list(range(1943, 1963)), (250, 115, 480, 285), H_800,
           os.path.join(P3, "exact_water8_early_f1943_1962.png"), cols=5, zoom=1.45, prefix="w8")

# 2. G01 (UNUSED 30fps HD) f=7828..7888 every 4 frames (16 tiles, 0.13s step!) on (3,1)-(5,3)
g01_rows = list(csv.DictReader(open(os.path.join(TELEM, "G01_telemetry_v2.csv"), encoding="utf-8")))
make_strip("tmp/cc/film/G01/battle.mp4", g01_rows, list(range(7828, 7892, 4)), (500, 230, 960, 570), H_1600,
           os.path.join(P3, "exact_G01_HD_f7828_7888.png"), cols=4, zoom=0.78, prefix="G01")
