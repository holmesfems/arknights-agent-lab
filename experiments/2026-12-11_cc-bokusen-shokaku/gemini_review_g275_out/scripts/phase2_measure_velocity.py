"""Phase 2 Quantitative Flying-Enemy Velocity & Deceleration Analysis (30fps HD D02 + cross-video check).
1. Calibrate exact 1600x900 board homography H (tile coords x in [0,10], y in [0,6] <-> pixel coords).
2. Track Cloud Thieves (Route 7, Route 8, Route 9) at 0.1s resolution in D02 (31.0..42.85s) WITH Wang stone chains.
3. Track UN-SLOWED Wave 3 Cloud Thieves (Route 17, 18, 19) in D02 (110.5..114.5s) to measure exact base speed v0!
4. Track Wave 3 Cloud Thieves AFTER character theft in D02 (115.0..139.8s) to measure post-steal speed & stone slow!
5. Compare multiple deceleration hypotheses (0.50, 0.25, 0.125, floor 0.10, paired_slow, stop/stun) quantitatively
   and save matplotlib plots + visual crosshair verification sheets!
"""
import csv
import json
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
P2 = os.path.join(OUT, "phase2_flying")
os.makedirs(P2, exist_ok=True)

# 1. Exact board corners in 1600x900 (verified against D02_1600x900_pixel_grid.png)
# World (0,0) = top-left corner of tile (0,0); World (10,6) = bottom-right corner of tile (9,5)
# Tile (cx, cy) center is at world (cx + 0.5, cy + 0.5)
world_pts = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 6.0], [0.0, 6.0]], dtype=np.float32)
img_pts = np.array([[317.0, 173.0], [1283.0, 173.0], [1402.0, 709.0], [198.0, 709.0]], dtype=np.float32)
H_w2i = cv2.getPerspectiveTransform(world_pts, img_pts)
H_i2w = cv2.getPerspectiveTransform(img_pts, world_pts)


def w2i(wx, wy):
    p = np.array([[[wx, wy]]], dtype=np.float32)
    q = cv2.perspectiveTransform(p, H_w2i)[0, 0]
    return float(q[0]), float(q[1])


def i2w(px, py):
    p = np.array([[[px, py]]], dtype=np.float32)
    q = cv2.perspectiveTransform(p, H_i2w)[0, 0]
    return float(q[0]), float(q[1])


d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")

# Verify homography on f=539 by drawing tile grid!
cap.set(cv2.CAP_PROP_POS_FRAMES, 539)
_, f539 = cap.read()
ov = f539.copy()
for x in range(11):
    p1, p2 = w2i(x, 0), w2i(x, 6)
    cv2.line(ov, (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), (0, 255, 0), 1)
for y in range(7):
    p1, p2 = w2i(0, y), w2i(10, y)
    cv2.line(ov, (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), (0, 255, 0), 1)
for cx in range(10):
    for cy in range(6):
        px, py = w2i(cx + 0.5, cy + 0.5)
        cv2.putText(ov, f"{cx},{cy}", (int(px) - 18, int(py) + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
cv2.imwrite(os.path.join(P2, "D02_homography_verify.png"), ov)
print("Saved D02_homography_verify.png")


def find_frame(rows_meta, target_gt):
    bi, bd = None, 999.0
    for i, r in enumerate(rows_meta):
        if r["est_game_t"] != "" and r["mode"] in ("1x", "slow"):
            d = abs(float(r["est_game_t"]) - target_gt)
            if d < bd:
                bd = d
                bi = i
    return bi


# 2. Track the 3 opening Cloud Thieves in D02 (30.0s .. 42.85s) using multi-frame visual tracking on their red/gold hat+wings + HP bar!
# First, extract clean templates of the 3 stationary thieves at gt=20.0s (f=1541, BEFORE stone chains!)
# Wait: at f=539 (gt=0.5s), all 3 thieves are stationary at their exact start positions:
#   Route 8 (top): tile (9,3) -> world center (9.5, 3.5)
#   Route 7 (mid): tile (9,4) -> world center (9.5, 4.5)
#   Route 9 (bot): tile (9,5) -> world center (9.5, 5.5)
# Note: flying sprites are vertically offset above their ground tile center! Let's measure the exact sprite offset at f=539 (stationary)
# AND track displacement (dx_world, dy_world) relative to the exact stationary reference at gt=31.0s!
# Even better: track the ORANGE HP BAR right below each thief! Wait: their HP bar is fixed relative to the enemy's exact world position,
# NEVER animates/flaps wings, and is a crisp solid horizontal orange bar after Detonation #1 (22.4s)!!
# Let's check if their orange HP bars are crisp and non-overlapping at gt=31.0s..42.85s!

f_ref = find_frame(d02_rows, 31.5)
cap.set(cv2.CAP_PROP_POS_FRAMES, f_ref)
_, im_ref = cap.read()
# Save zoomed right column at 31.5s, 33.5s, 35.5s, 37.5s, 39.5s, 41.5s, 42.7s with 10px coordinate ruler + world grid!
ts_check = [31.5, 32.5, 33.5, 34.5, 35.5, 36.5, 37.5, 38.5, 39.5, 40.5, 41.5, 42.7]
tiles = []
for t in ts_check:
    fi = find_frame(d02_rows, t)
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    _, im = cap.read()
    # Draw world grid lines for x=9.0, 9.5, 10.0, 10.5 and y=3.0..6.0
    ov2 = im.copy()
    for wx in [9.0, 9.25, 9.5, 9.75, 10.0, 10.25, 10.5]:
        p1, p2 = w2i(wx, 2.5), w2i(wx, 6.0)
        col = (0, 255, 0) if abs(wx - round(wx)) < 0.01 else (0, 140, 140)
        cv2.line(ov2, (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), col, 1)
    for wy in [3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0]:
        p1, p2 = w2i(8.8, wy), w2i(10.8, wy)
        col = (0, 255, 0) if abs(wy - round(wy)) < 0.01 else (0, 140, 140)
        cv2.line(ov2, (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), col, 1)
    sub = ov2[250:730, 1230:1550]
    cv2.rectangle(sub, (0, 0), (sub.shape[1], 24), (0, 0, 0), -1)
    cv2.putText(sub, f"D02 f={fi} gt={d02_rows[fi]['est_game_t']}s", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1)
    tiles.append(sub)
h, w = tiles[0].shape[:2]
canvas = np.zeros((3 * h, 4 * w, 3), dtype=np.uint8)
for k, im in enumerate(tiles):
    rr, cc = divmod(k, 4)
    canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
cv2.imwrite(os.path.join(P2, "D02_HD_grid_thieves_31_42s.png"), canvas)
print("Saved D02_HD_grid_thieves_31_42s.png")

# 3. Also draw world grid on UN-SLOWED Wave 3 spawn (110.5..114.5s, every 0.35s) in D02!
ts_w3 = [110.5, 110.85, 111.2, 111.55, 111.9, 112.25, 112.6, 112.95, 113.3, 113.65, 114.0, 114.4]
tiles3 = []
for t in ts_w3:
    fi = find_frame(d02_rows, t)
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    _, im = cap.read()
    ov2 = im.copy()
    for wx in [8.0, 8.5, 9.0, 9.5, 10.0]:
        p1, p2 = w2i(wx, 2.5), w2i(wx, 6.0)
        col = (0, 255, 0) if abs(wx - round(wx)) < 0.01 else (0, 140, 140)
        cv2.line(ov2, (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), col, 1)
    for wy in [3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0]:
        p1, p2 = w2i(7.8, wy), w2i(10.5, wy)
        col = (0, 255, 0) if abs(wy - round(wy)) < 0.01 else (0, 140, 140)
        cv2.line(ov2, (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), col, 1)
    sub = ov2[250:730, 1100:1520]
    cv2.rectangle(sub, (0, 0), (sub.shape[1], 24), (0, 0, 0), -1)
    cv2.putText(sub, f"D02 f={fi} gt={d02_rows[fi]['est_game_t']}s", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1)
    tiles3.append(sub)
h, w = tiles3[0].shape[:2]
canvas3 = np.zeros((3 * h, 4 * w, 3), dtype=np.uint8)
for k, im in enumerate(tiles3):
    rr, cc = divmod(k, 4)
    canvas3[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
cv2.imwrite(os.path.join(P2, "D02_HD_grid_wave3_unslowed_110_114s.png"), canvas3)
print("Saved D02_HD_grid_wave3_unslowed_110_114s.png")

cap.release()
