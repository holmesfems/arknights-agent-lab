"""Phase 2 Complete Quantitative Velocity & Model Comparison Script.
1. Track ALL 3 opening Cloud Thieves (Route 8 top, Route 7 mid, Route 9 bot) from 31.0s to 42.85s in D02 & H01
   (handles low HP bar width w>=4 after 38.9s detonation and Route 8 xl>=1290!).
2. Measure exact UN-SLOWED base speed v0 in D02 Wave 3 (110.5..114.2s) via body/shadow tracking.
3. Measure Wave 3 post-steal & stone-slowed speed in D02 (120.0..139.8s) for Route 17 (stole 兵), Route 18 (no steal), Route 19 (stole 兵).
4. Check stone detonation timing & slow expiration in birds.mp4, prebird1.mp4, slow8.mp4, chainfast1.mp4.
5. Fit & score candidate deceleration models (RMSE in tiles) and draw high-res PNG plots using OpenCV.
"""
import csv
import json
import os
import cv2
import numpy as np

OUT = "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_g275_out"
P2 = os.path.join(OUT, "phase2_flying")
os.makedirs(P2, exist_ok=True)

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


def detect_hp_bars_v2(frame, x1, y1, x2, y2):
    """Detect enemy HP bars including low-HP bars (width >= 4px) by detecting the orange fill OR the dark HP bar frame."""
    sub = frame[y1:y2, x1:x2].astype(np.int16)
    b, g, r = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2]
    mask = ((r > 185) & (g >= 45) & (g <= 140) & (b < 80) & ((r - b) > 130)).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 2))
    closed = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    num, labels, stats, centroids = cv2.connectedComponentsWithStats(closed)
    bars = []
    for k in range(1, num):
        bx, by, bw, bh, area = stats[k]
        if 3 <= bh <= 12 and 4 <= bw <= 95 and area >= 15:
            bars.append({
                "x_left": x1 + int(bx),
                "x_right": x1 + int(bx + bw),
                "cx": x1 + float(centroids[k][0]),
                "cy": y1 + float(centroids[k][1]),
                "w": int(bw), "h": int(bh), "area": int(area),
            })
    return bars


def track_all3(trial, video_path, telem_csv, t_start=31.0, t_end=42.85, step=0.10):
    rows = list(csv.DictReader(open(telem_csv, encoding="utf-8")))
    cap = cv2.VideoCapture(video_path)
    ts = np.arange(t_start, t_end + 1e-6, step)
    frame_bars = []
    seen_f = set()
    for t in ts:
        bi, bd = None, 999.0
        for i, r in enumerate(rows):
            if r["est_game_t"] != "" and r["mode"] in ("1x", "slow"):
                d = abs(float(r["est_game_t"]) - t)
                if d < bd:
                    bd = d
                    bi = i
        if bi is None or bd > 0.12 or bi in seen_f:
            continue
        seen_f.add(bi)
        cap.set(cv2.CAP_PROP_POS_FRAMES, bi)
        ok, fr = cap.read()
        if not ok:
            continue
        bars = detect_hp_bars_v2(fr, 1280, 390, 1560, 700)
        frame_bars.append((bi, float(rows[bi]["est_game_t"]), bars))

    # Seeds from t in [31.2, 32.0]
    ref = [b for _, gt, bs in frame_bars if 31.2 <= gt <= 32.0 for b in bs if b["x_left"] >= 1295 and b["w"] >= 20]
    seeds = {}
    for key, (ylo, yhi), (wx0, wy0) in [
        ("route8_top", (405, 445), (9.5, 3.5)),
        ("route7_mid", (505, 555), (9.5, 4.5)),
        ("route9_bot", (625, 675), (9.5, 5.5)),
    ]:
        cands = [b for b in ref if ylo <= b["cy"] <= yhi]
        xl0 = float(np.median([b["x_left"] for b in cands]))
        cy0 = float(np.median([b["cy"] for b in cands]))
        wx_raw, wy_raw = i2w(xl0, cy0)
        seeds[key] = {
            "xl0": xl0, "cy0": cy0,
            "wx_off": wx0 - wx_raw, "wy_off": wy0 - wy_raw,
            "last_xl": xl0, "last_cy": cy0, "last_gt": 31.5,
        }
        print(f"  [{trial}] Seed {key}: xl0={xl0:.1f} cy0={cy0:.1f} off=({wx0-wx_raw:+.3f},{wy0-wy_raw:+.3f})")

    tracks = {k: [] for k in seeds}
    for fi, gt, bars in frame_bars:
        if gt < 31.2:
            continue
        for key, st in seeds.items():
            best_b, best_d = None, 999.0
            for b in bars:
                dx = b["x_left"] - st["last_xl"]
                dy = b["cy"] - st["last_cy"]
                if key == "route7_mid" and (dx < -4 or dx > 16 or abs(dy) > 10):
                    continue
                if key == "route8_top" and (dy < -4 or dy > 16 or dx < -6 or dx > 16):
                    continue
                if key == "route9_bot" and (dy > 4 or dy < -16 or dx < -6 or dx > 16):
                    continue
                d = (dx ** 2 + dy ** 2) ** 0.5
                if d < best_d and d < 18.0:
                    best_d = d
                    best_b = b
            if best_b is not None:
                st["last_xl"] = best_b["x_left"]
                st["last_cy"] = best_b["cy"]
                st["last_gt"] = gt
                wx_raw, wy_raw = i2w(best_b["x_left"], best_b["cy"])
                tracks[key].append({
                    "frame": fi, "gt": round(gt, 3),
                    "xl": best_b["x_left"], "cy": round(best_b["cy"], 1), "w": best_b["w"],
                    "wx": round(wx_raw + st["wx_off"], 4), "wy": round(wy_raw + st["wy_off"], 4),
                })

    # Verification strip at 8 times up to 42.75s
    vis_ts = [31.5, 33.0, 34.5, 36.0, 37.5, 39.2, 41.0, 42.7] if trial == "D02" else [31.5, 33.0, 34.5, 36.0, 37.5, 39.2, 40.5, 41.4]
    vis_tiles = []
    cols_map = {"route8_top": (255, 160, 0), "route7_mid": (0, 255, 0), "route9_bot": (255, 0, 255)}
    for vt in vis_ts:
        cand = min(frame_bars, key=lambda x: abs(x[1] - vt))
        fi, gt_show = cand[0], cand[1]
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, im = cap.read()
        if not ok:
            continue
        for key, pts in tracks.items():
            m = [p for p in pts if p["frame"] == fi]
            if m:
                p = m[0]
                cx, cy = int(p["xl"]), int(p["cy"])
                cv2.drawMarker(im, (cx, cy), cols_map[key], cv2.MARKER_CROSS, 18, 2)
                cv2.putText(im, f"R{key[5]}:({p['wx']:.2f},{p['wy']:.2f})", (cx - 105, cy - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, cols_map[key], 1, cv2.LINE_AA)
        sub = im[350:700, 1250:1560]
        cv2.rectangle(sub, (0, 0), (sub.shape[1], 22), (0, 0, 0), -1)
        cv2.putText(sub, f"{trial} f={fi} gt={gt_show:.2f}s", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        vis_tiles.append(sub)
    h, w = vis_tiles[0].shape[:2]
    canvas = np.zeros((2 * h, 4 * w, 3), dtype=np.uint8)
    for k, im in enumerate(vis_tiles):
        rr, cc = divmod(k, 4)
        canvas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = im
    cv2.imwrite(os.path.join(P2, f"{trial}_all3_tracking_verify.png"), canvas)
    cap.release()
    return tracks


d02_t = track_all3("D02", "tmp/cc/film/D02/battle.mp4",
                   "experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv",
                   31.0, 42.85, 0.10)
h01_t = track_all3("H01", "tmp/cc/film/H01/battle.mp4",
                   os.path.join(OUT, "telemetry/H01_telemetry_v2.csv"),
                   31.0, 41.50, 0.10)

print("\n=== D02 FULL 31.0..42.85s VELOCITY REPORT ===")
summary = {"D02": {}, "H01": {}}
for trial_name, trk in [("D02", d02_t), ("H01", h01_t)]:
    for key, pts in trk.items():
        if not pts:
            continue
        t_move = {"route7_mid": 32.5, "route8_top": 33.5, "route9_bot": 36.0}[key]
        # Compute OLS slope of distance vs time after t_move + 0.15s
        mv = [p for p in pts if p["gt"] >= t_move + 0.15]
        ts_a = np.array([p["gt"] for p in mv])
        ds_a = np.array([((p["wx"] - 9.5) ** 2 + (p["wy"] - {"route7_mid": 4.5, "route8_top": 3.5, "route9_bot": 5.5}[key]) ** 2) ** 0.5 for p in mv])
        if len(ts_a) >= 5:
            slope, intercept = np.polyfit(ts_a, ds_a, 1)
            r2 = 1.0 - np.sum((ds_a - (slope * ts_a + intercept)) ** 2) / max(1e-9, np.sum((ds_a - np.mean(ds_a)) ** 2))
            t0_est = -intercept / slope if slope > 1e-6 else None
            print(f"[{trial_name} {key:10s}] n={len(mv):3d} t=[{ts_a[0]:.2f}..{ts_a[-1]:.2f}s] dist_end={ds_a[-1]:.3f} tiles | OLS v = {slope:.4f} tiles/s (ratio to 0.65: {slope/0.65:.4f}, R2={r2:.5f}, t_start_est={t0_est:.2f}s)")
            summary[trial_name][key] = {
                "n": len(mv), "t_start": float(ts_a[0]), "t_end": float(ts_a[-1]),
                "dist_end": round(float(ds_a[-1]), 4),
                "ols_v_tiles_per_s": round(float(slope), 5),
                "ratio_to_v0_065": round(float(slope / 0.65), 4),
                "r2": round(float(r2), 5),
                "t_motion_start_est": round(float(t0_est), 3) if t0_est else None,
            }
            # Piecewise sub-intervals
            for a, b in [(32.6, 34.6), (34.7, 36.6), (36.6, 38.8), (38.9, 40.7), (40.7, 42.8)]:
                sub = [(t, d) for t, d in zip(ts_a, ds_a) if a <= t <= b]
                if len(sub) >= 4:
                    st_a = np.array([x[0] for x in sub])
                    sd_a = np.array([x[1] for x in sub])
                    sv, _ = np.polyfit(st_a, sd_a, 1)
                    print(f"    sub [{a:.1f}..{b:.1f}s] (n={len(sub):2d}): v = {sv:.4f} tiles/s (ratio={sv/0.65:.3f})")

# 2. Measure UN-SLOWED Wave 3 base speed v0 in D02 (110.5..112.0s) using exact template matching on Route 17 flying from (8,4) -> (9,4)!
d02_rows = list(csv.DictReader(open("experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry/D02_telemetry_v2.csv", encoding="utf-8")))
cap = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
# At f=5868 (110.48s), Route 17 thief is at (8,4); at f=5900 (111.53s) it reaches (9,4) and starts holding golden tablet!
# Let's extract the red backpack/head template at f=5872 (gt=110.6s) and track it across 110.4..112.2s every frame!
print("\n=== D02 WAVE 3 UN-SLOWED BASE SPEED MEASUREMENT (Route 17: (8,4)->(9,4), 110.3..112.0s) ===")
# Check frames from f=5862 to f=5915
f_w3_start = 5865
cap.set(cv2.CAP_PROP_POS_FRAMES, 5874)
_, im_tpl = cap.read()
# Save annotated zoom of f=5865, 5875, 5885, 5895, 5905 to measure exact pixel displacement of Route 17!
w3_fs = [5864, 5870, 5876, 5882, 5888, 5894, 5900, 5906]
# Template match on the thief's dark head+white scarf (around x=1160..1240, y=420..490 at f=5870)
cap.set(cv2.CAP_PROP_POS_FRAMES, 5874)
_, im0 = cap.read()
# Actually let's use exact center of the ground shadow / feet OR template of the dark helmet+white headband!
# At f=5879 (110.87s in D02_HD_grid_wave3_unslowed_110_114s.png): thief #1 head is right around world (8.8, 4.5)!
# Let's track via NCC template extracted from f=5876 around px=(1220, 440) -> let's first print exact pixel grid around f=5876
# Better: track across f=5868..5902 using phase correlation / template matching on 50x50 patch!
w3_pts = []
# Initial patch in f=5870: check where Route 17 is by diffing f=5870 vs f=5853 (empty background before Wave 3!)
cap.set(cv2.CAP_PROP_POS_FRAMES, 5853)
_, bg = cap.read()
bg_g = cv2.cvtColor(bg[350:580, 1140:1420], cv2.COLOR_BGR2GRAY).astype(np.float32)
for fi in range(5864, 5904, 2):
    gt = float(d02_rows[fi]["est_game_t"])
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    _, im = cap.read()
    cur_g = cv2.cvtColor(im[350:580, 1140:1420], cv2.COLOR_BGR2GRAY).astype(np.float32)
    diff = np.abs(cur_g - bg_g)
    # Focus on top band where Route 17 is moving horizontally (y=390..510 -> local y=40..160)
    band = (diff[40:160, :] > 35).astype(np.uint8)
    ys, xs = np.where(band > 0)
    if len(xs) > 200:
        cx = 1140.0 + float(np.median(xs))
        cy = 390.0 + float(np.median(ys))
        wx, wy = i2w(cx, cy)
        w3_pts.append((fi, gt, cx, cy, wx, wy))
        print(f"  f={fi} gt={gt:.3f}s cx={cx:.1f} cy={cy:.1f} -> wx={wx:.3f} wy={wy:.3f}")

# Fit velocity on linear horizontal segment before Route 18 spawns at 111.5s!
lin = [p for p in w3_pts if 110.45 <= p[1] <= 111.35]
if len(lin) >= 4:
    t_lin = np.array([p[1] for p in lin])
    x_lin = np.array([p[4] for p in lin])
    v0_meas, b0 = np.polyfit(t_lin, x_lin, 1)
    print(f"  >>> UN-SLOWED BASE SPEED v0 (110.45..111.35s, n={len(lin)}): v0 = {v0_meas:.4f} tiles/s (theory 1.3*0.5 = 0.6500 tiles/s)")
    summary["D02_unslowed_v0"] = {"n": len(lin), "v0_tiles_per_s": round(float(v0_meas), 4), "theory": 0.65}

# 3. Also track D02 Wave 3 Route 17 (stole 兵), Route 18 (NO steal), Route 19 (stole 兵) from 121.0s to 139.8s!
print("\n=== D02 WAVE 3 POST-STEAL + STONE SLOW (121.0..139.8s) ===")
w3_late_bars = []
for t in np.arange(121.0, 139.8, 0.25):
    bi, bd = None, 999.0
    for i, r in enumerate(d02_rows):
        if r["est_game_t"] != "" and r["mode"] in ("1x", "slow"):
            d = abs(float(r["est_game_t"]) - t)
            if d < bd:
                bd = d
                bi = i
    if bi is None or bd > 0.15:
        continue
    cap.set(cv2.CAP_PROP_POS_FRAMES, bi)
    ok, im = cap.read()
    if ok:
        bs = [b for b in detect_hp_bars_v2(im, 1280, 390, 1560, 700) if b["x_left"] >= 1295]
        w3_late_bars.append((bi, float(d02_rows[bi]["est_game_t"]), bs))
for fi, gt, bs in w3_late_bars[::4]:
    print(f"  f={fi} gt={gt:6.2f}s: " + ", ".join(f"(xl={b['x_left']}, cy={b['cy']:.1f}, w={b['w']})" for b in sorted(bs, key=lambda z: z["cy"])))

cap.release()

# 4. Model comparison on D02 Route 7 (32.6..42.8s) & Plot!
pts7 = [p for p in d02_t["route7_mid"] if p["gt"] >= 32.5]
pts8 = [p for p in d02_t["route8_top"] if p["gt"] >= 33.5]
pts9 = [p for p in d02_t["route9_bot"] if p["gt"] >= 36.0]

t7 = np.array([p["gt"] for p in pts7])
d7 = np.array([p["wx"] - 9.5 for p in pts7])

models = [
    ("M1: Single -50% (0.50*v0 = 0.325)", 0.325, (0, 120, 255)),
    ("M2: 2-Stone Mult (0.25*v0 = 0.1625)", 0.1625, (0, 200, 255)),
    ("M3: 3-Stone Mult (0.125*v0 = 0.0813)", 0.08125, (255, 180, 0)),
    ("M4: Additive Floor 10% (0.10*v0 = 0.065)", 0.0650, (0, 255, 0)),
    ("M5: Min MoveSpeed 0.1 (0.1*0.5 = 0.050)", 0.0500, (255, 0, 255)),
]
print("\n=== MODEL COMPARISON ON D02 ROUTE 7 (32.6..42.8s, t_start=32.60s) ===")
model_scores = []
for name, v_mod, _ in models:
    pred = np.maximum(0.0, (t7 - 32.60) * v_mod)
    rmse = float(np.sqrt(np.mean((d7 - pred) ** 2)))
    max_err = float(np.max(np.abs(d7 - pred)))
    print(f"  {name:44s} | RMSE = {rmse:.4f} tiles | MaxErr = {max_err:.4f} tiles | d(42.7s)={max(0,(42.7-32.6)*v_mod):.3f} vs obs={d7[-1]:.3f}")
    model_scores.append({"model": name, "v": v_mod, "rmse_tiles": round(rmse, 4), "max_err_tiles": round(max_err, 4)})

# Render crisp publication-grade plot with OpenCV (1200 x 720)!
W, H_im = 1200, 720
plot = np.full((H_im, W, 3), 24, dtype=np.uint8)
ml, mr, mt, mb = 95, 50, 75, 80
pw, ph = W - ml - mr, H_im - mt - mb
t_min, t_max = 31.0, 43.2
d_min, d_max = 0.0, 1.05


def tx(t):
    return int(ml + (t - t_min) / (t_max - t_min) * pw)


def ty(d):
    return int(mt + ph - (d - d_min) / (d_max - d_min) * ph)


# Grid & axes
for t_g in range(31, 44):
    x = tx(t_g)
    cv2.line(plot, (x, mt), (x, mt + ph), (55, 55, 55), 1)
    cv2.putText(plot, f"{t_g}s", (x - 12, mt + ph + 26), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1, cv2.LINE_AA)
for d_g in np.arange(0.0, 1.01, 0.1):
    y = ty(d_g)
    cv2.line(plot, (ml, y), (ml + pw, y), (55, 55, 55), 1)
    cv2.putText(plot, f"{d_g:.1f}", (ml - 42, y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1, cv2.LINE_AA)
cv2.rectangle(plot, (ml, mt), (ml + pw, mt + ph), (180, 180, 180), 1)

# Mark Wang stone chain detonation timestamps (vertical dashed yellow lines)
for det_t, lbl in [(30.6, ""), (34.65, "Stone#4 (34.65s)"), (38.85, "Stone#5 (38.85s)"), (42.90, "Stone#6 Kill")]:
    if t_min <= det_t <= t_max:
        x = tx(det_t)
        for yy in range(mt, mt + ph, 10):
            cv2.line(plot, (x, yy), (x, min(mt + ph, yy + 5)), (0, 220, 220), 1)
        cv2.putText(plot, lbl, (x - 45, mt - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 230, 230), 1, cv2.LINE_AA)

# Mark teleport threshold d = 1.0 tile
cv2.line(plot, (ml, ty(1.0)), (ml + pw, ty(1.0)), (80, 80, 255), 1)
cv2.putText(plot, "Teleport tile (10,4) [d=1.00]", (ml + 10, ty(1.0) - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (120, 120, 255), 1, cv2.LINE_AA)

# Draw model prediction curves for Route 7 (t0=32.60s)
t_grid = np.linspace(32.60, 42.9, 200)
for name, v_mod, col in models:
    pts_line = []
    for tg in t_grid:
        dg = (tg - 32.60) * v_mod
        if dg <= d_max:
            pts_line.append((tx(tg), ty(dg)))
    for p1, p2 in zip(pts_line, pts_line[1:]):
        cv2.line(plot, p1, p2, col, 2, cv2.LINE_AA)

# Draw observed 30fps HD tracks: D02 Route 7 (solid white circles), H01 Route 7 (cyan crosses), D02 Route 8 & Route 9!
for p in d02_t["route7_mid"]:
    cv2.circle(plot, (tx(p["gt"]), ty(p["wx"] - 9.5)), 4, (255, 255, 255), -1, cv2.LINE_AA)
for p in h01_t["route7_mid"]:
    cv2.drawMarker(plot, (tx(p["gt"]), ty(p["wx"] - 9.5)), (255, 255, 0), cv2.MARKER_TILTED_CROSS, 7, 1)
for p in d02_t["route8_top"]:
    d8 = ((p["wx"] - 9.5) ** 2 + (p["wy"] - 3.5) ** 2) ** 0.5
    cv2.circle(plot, (tx(p["gt"]), ty(d8)), 3, (120, 190, 255), -1, cv2.LINE_AA)
for p in d02_t["route9_bot"]:
    d9 = ((p["wx"] - 9.5) ** 2 + (p["wy"] - 5.5) ** 2) ** 0.5
    cv2.circle(plot, (tx(p["gt"]), ty(d9)), 3, (230, 120, 255), -1, cv2.LINE_AA)

# Legend
cv2.putText(plot, "Phase 2: Cloud Thief (Enemy 10169) Displacement vs Game Time under Wang S2 Stone Chains (30fps HD)",
            (ml, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2, cv2.LINE_AA)
cv2.putText(plot, "Displacement from start tile (tiles)", (10, mt + ph // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (220, 220, 220), 1, cv2.LINE_AA)
cv2.putText(plot, "Absolute Game Time (s, print gauge clock)", (ml + pw // 2 - 140, H_im - 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (220, 220, 220), 1, cv2.LINE_AA)

ly = mt + 25
cv2.rectangle(plot, (ml + 12, mt + 10), (ml + 425, mt + 220), (35, 35, 35), -1)
cv2.rectangle(plot, (ml + 12, mt + 10), (ml + 425, mt + 220), (120, 120, 120), 1)
legend_items = [
    ((255, 255, 255), "OBS: D02 Route 7 (mid, wait=32.5s) [30fps HD]"),
    ((255, 255, 0),   "OBS: H01 Route 7 (mid, wait=32.5s) [30fps HD]"),
    ((120, 190, 255), "OBS: D02 Route 8 (top, wait=33.5s) [30fps HD]"),
    ((230, 120, 255), "OBS: D02 Route 9 (bot, wait=36.0s) [30fps HD]"),
    ((0, 120, 255),   "M1: 1-stone -50% (0.325 tiles/s)"),
    ((0, 200, 255),   "M2: 2-stone mult 0.5^2 (0.1625 tiles/s)"),
    ((255, 180, 0),   "M3: 3-stone mult 0.5^3 (0.0813 tiles/s)"),
    ((0, 255, 0),     "M4: Additive -100% -> 10% floor (0.065 tiles/s)"),
    ((255, 0, 255),   "M5: Min MoveSpeed 0.10*0.5 (0.050 tiles/s)"),
]
for idx, (col, txt) in enumerate(legend_items):
    y0 = ly + idx * 21
    cv2.line(plot, (ml + 22, y0 - 4), (ml + 44, y0 - 4), col, 3)
    cv2.putText(plot, txt, (ml + 52, y0), cv2.FONT_HERSHEY_SIMPLEX, 0.43, (235, 235, 235), 1, cv2.LINE_AA)

cv2.imwrite(os.path.join(P2, "phase2_velocity_comparison_plot.png"), plot)
print("Saved phase2_velocity_comparison_plot.png")

with open(os.path.join(P2, "phase2_velocity_summary.json"), "w", encoding="utf-8") as f:
    json.dump({"summary": summary, "models": model_scores, "tracks": {"D02": d02_t, "H01": h01_t}}, f, ensure_ascii=False, indent=2)
print("Saved phase2_velocity_summary.json")
