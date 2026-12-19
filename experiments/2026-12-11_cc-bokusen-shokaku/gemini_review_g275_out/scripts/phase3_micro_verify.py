"""Phase 3 Micro-Verification of 5 Diagnostic Fish Movement Cases (100% blind to HUMAN_RULINGS / g275/SPEC).
Draws exact tile coordinate labels (3,0)..(6,3) on zoomed frames so every tile state & transition is 100% unambiguous!
"""
import csv
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
TELEM = os.path.join(OUT, "telemetry")
P3 = os.path.join(OUT, "phase3_fish")

# Homography for 1600x900 (and half-scale 800x450)
world_pts = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 6.0], [0.0, 6.0]], dtype=np.float32)
img_pts_1600 = np.array([[317.0, 173.0], [1283.0, 173.0], [1402.0, 709.0], [198.0, 709.0]], dtype=np.float32)
H_1600 = cv2.getPerspectiveTransform(world_pts, img_pts_1600)
H_800 = cv2.getPerspectiveTransform(world_pts, img_pts_1600 * 0.5)


def draw_grid_labels(im, H, tiles_to_mark):
    out = im.copy()
    for tx, ty in tiles_to_mark:
        pts = np.array([[[tx, ty], [tx + 1, ty], [tx + 1, ty + 1], [tx, ty + 1]]], dtype=np.float32)
        poly = cv2.perspectiveTransform(pts, H)[0].astype(np.int32)
        cv2.polylines(out, [poly], True, (0, 220, 220), 1)
        c = cv2.perspectiveTransform(np.array([[[tx + 0.15, ty + 0.88]]], dtype=np.float32), H)[0, 0]
        cv2.putText(out, f"{tx},{ty}", (int(c[0]), int(c[1])), cv2.FONT_HERSHEY_SIMPLEX,
                    0.42 if H is H_1600 else 0.32, (0, 255, 255), 1, cv2.LINE_AA)
    return out


def make_labeled_sheet(vid, rows_meta, frames, box, H, mark_tiles, out_path, cols=5, zoom=1.0, prefix=""):
    cap = cv2.VideoCapture(vid)
    tiles = []
    for fi in frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        if not ok:
            continue
        fr = draw_grid_labels(fr, H, mark_tiles)
        x1, y1, x2, y2 = box
        sub = fr[y1:y2, x1:x2]
        if zoom != 1.0:
            sub = cv2.resize(sub, (int(sub.shape[1] * zoom), int(sub.shape[0] * zoom)),
                             interpolation=cv2.INTER_AREA if zoom < 1 else cv2.INTER_CUBIC)
        gt = rows_meta[fi]["est_game_t"] if fi < len(rows_meta) else ""
        cv2.rectangle(sub, (0, 0), (sub.shape[1], 20), (0, 0, 0), -1)
        cv2.putText(sub, f"{prefix} f={fi} gt={gt}s", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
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


def find_near(rows_meta, ts):
    res = []
    for t in ts:
        bi = min((i for i, r in enumerate(rows_meta) if r["est_game_t"] != "" and r["mode"] in ("1x", "slow")),
                 key=lambda i: abs(float(rows_meta[i]["est_game_t"]) - t))
        if bi not in res:
            res.append(bi)
    return res


mark_mid = [(3, 0), (4, 0), (5, 0), (6, 0), (3, 1), (3, 2), (4, 2), (4, 3), (5, 3), (6, 3)]

# Case 3A: Run 50 f=666..696 (107.2..112.6s) — (3,1)=山! Did fish enter (4,3) and refuse to submerge into dead-end (4,2)?
r50_rows = list(csv.DictReader(open(os.path.join(TELEM, "run50_telemetry_v2.csv"), encoding="utf-8")))
f3a = [fi for fi in range(666, 702, 2) if r50_rows[fi]["mode"] in ("1x", "slow")][:15]
make_labeled_sheet("tmp/cc/rec/run50.mp4", r50_rows, f3a, (280, 120, 560, 320), H_800, mark_mid,
                   os.path.join(P3, "micro_3A_run50_deadend43.png"), cols=5, zoom=1.25, prefix="run50")

# Case 3B + 3E: water8 f=1932..2044 (148.3..156.7s) — (3,2)=財! Track BOTH central fish AND (4,0) intruder origin!
w8_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/water8_telemetry_v2.csv", encoding="utf-8")))
f3b = [fi for fi in range(1932, 1986, 3) if w8_rows[fi]["mode"] in ("1x", "slow")][:15]
make_labeled_sheet("tmp/cc/water8.mp4", w8_rows, f3b, (250, 55, 620, 300), H_800, mark_mid,
                   os.path.join(P3, "micro_3B_water8_148_155s.png"), cols=5, zoom=1.05, prefix="water8")

f3e = [fi for fi in range(1982, 2045) if w8_rows[fi]["mode"] in ("1x", "slow")]
# Pick ~20 evenly spaced frames from f3e (especially dense around f=1998..2044!)
f3e_sel = sorted(set(f3e[::2] + [fi for fi in range(2024, 2045) if fi in f3e]))[-20:]
make_labeled_sheet("tmp/cc/water8.mp4", w8_rows, f3e_sel, (250, 45, 660, 290), H_800, mark_mid,
                   os.path.join(P3, "micro_3E_water8_intruder_origin.png"), cols=5, zoom=0.95, prefix="water8")

# Case 3C: G01 (UNUSED 30fps HD) 144.8..150.4s (every 0.38s) — multi-fish crowding on (4,3)-(4,2)-(3,2)-(3,1)!
g01_rows = list(csv.DictReader(open(os.path.join(TELEM, "G01_telemetry_v2.csv"), encoding="utf-8")))
f3c = find_near(g01_rows, np.arange(144.8, 150.5, 0.38))
make_labeled_sheet("tmp/cc/film/G01/battle.mp4", g01_rows, f3c, (500, 140, 1060, 580), H_1600, mark_mid,
                   os.path.join(P3, "micro_3C_G01_HD_crowding_145_150s.png"), cols=5, zoom=0.62, prefix="G01")

# Case 3D: G01 (UNUSED 30fps HD) 152.5..158.0s (every 0.38s) — (4,3)/(4,2) both '兵', only (3,2) & (3,1) empty!
f3d = find_near(g01_rows, np.arange(152.5, 158.2, 0.38))
make_labeled_sheet("tmp/cc/film/G01/battle.mp4", g01_rows, f3d, (500, 140, 1180, 580), H_1600, mark_mid,
                   os.path.join(P3, "micro_3D_G01_HD_late_152_158s.png"), cols=5, zoom=0.55, prefix="G01")
