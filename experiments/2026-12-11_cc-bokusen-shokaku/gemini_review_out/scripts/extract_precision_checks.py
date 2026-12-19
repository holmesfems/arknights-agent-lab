"""Precision verification checks for Phase 2:
1. E05b Tragodia exact HP bar measurement & hit timestamps + E05 Ines departure (97-100s)
2. D02 defeat (167-169.4s) zoomed upper-defense-point sequence
3. water8 fish tracking (146-156.7s) zoomed upper-half sequence & mountain loss
4. D02 20.0s (0->1 kill) frame-difference localization across full board
5. Full kill timeline comparison across water8, shadow138, D02, E05+E05b
"""
import csv
import json
import os
import cv2
import numpy as np

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
TEL_DIR = os.path.join(EXP_DIR, "gemini_review_out", "telemetry")
EV_DIR = os.path.join(EXP_DIR, "gemini_review_out", "evidence")
os.makedirs(EV_DIR, exist_ok=True)


def load_tel(trial):
    with open(os.path.join(TEL_DIR, f"{trial}_telemetry_v2.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def make_sheet(video_path, items, out_path, cols=3, tile_w=640, tile_h=400, crop_box=None):
    cap = cv2.VideoCapture(video_path)
    n = len(items)
    rcnt = (n + cols - 1) // cols
    sheet = np.zeros((rcnt * tile_h, cols * tile_w, 3), dtype=np.uint8)
    for k, (fi, lbl) in enumerate(items):
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, img = cap.read()
        if not ok:
            continue
        if crop_box is not None:
            h, w = img.shape[:2]
            sx, sy = w / 1600.0, h / 900.0
            x1, y1, x2, y2 = [int(round(v)) for v in (crop_box[0]*sx, crop_box[1]*sy, crop_box[2]*sx, crop_box[3]*sy)]
            img = img[y1:y2, x1:x2]
        resized = cv2.resize(img, (tile_w, tile_h), interpolation=cv2.INTER_AREA)
        cv2.rectangle(resized, (0, 0), (tile_w, 26), (0, 0, 0), -1)
        cv2.putText(resized, lbl, (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 255, 255), 1, cv2.LINE_AA)
        rr, cc = divmod(k, cols)
        sheet[rr*tile_h:(rr+1)*tile_h, cc*tile_w:(cc+1)*tile_w] = resized
    cap.release()
    cv2.imwrite(out_path, sheet)
    print(f"Saved {out_path} ({n} frames)")


def check_e05b_hp_precise():
    rows = load_tel("E05b")
    cap = cv2.VideoCapture("tmp/cc/film/E05b/battle.mp4")
    # Locate Tragodia's cyan HP bar on unpaused frame 120 (x=680..830, y=220..310)
    cap.set(cv2.CAP_PROP_POS_FRAMES, 120)
    _, f120 = cap.read()
    roi = f120[220:320, 680:830].astype(np.int16)
    b, g, r = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
    # Operator HP bar in Arknights is bright sky-blue/cyan: B>180, G>140, R<110
    cyan = (b > 175) & (g > 135) & (r < 115) & ((b - r) > 90)
    row_cnt = cyan.sum(axis=1)
    best_ys = np.where(row_cnt > 40)[0] + 220
    print("=== E05b Tragodia HP bar precise localization (f=120) ===")
    print("  cyan rows:", best_ys.tolist(), "counts:", row_cnt[row_cnt > 40].tolist())
    # Group contiguous y bands
    bands = []
    for y in best_ys:
        if not bands or y > bands[-1][-1] + 2:
            bands.append([int(y)])
        else:
            bands[-1].append(int(y))
    for bi, bd in enumerate(bands):
        xs = np.where(cyan[bd[0] - 220])[0] + 680
        print(f"  band {bi}: y={bd[0]}..{bd[-1]}, x={xs[0]}..{xs[-1]} (width={xs[-1]-xs[0]+1})")

    if not bands:
        cap.release()
        return
    # Pick the widest band (Tragodia's HP bar at (4,1))
    bd = max(bands, key=lambda bnd: int(np.where(cyan[bnd[0] - 220])[0][-1] - np.where(cyan[bnd[0] - 220])[0][0]))
    xs0 = np.where(cyan[bd[0] - 220])[0] + 680
    x1, x2 = int(xs0[0]) - 2, int(xs0[-1]) + 2
    y1, y2 = bd[0] - 1, bd[-1] + 2
    full_w = int(xs0[-1] - xs0[0] + 1)

    # Scan EVERY frame of E05b (0..570)
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    hp_series = []
    for fi in range(len(rows)):
        ok, frame = cap.read()
        if not ok:
            break
        if rows[fi]["mode"] in ("paused", "paused_sel"):
            continue
        sub = frame[y1:y2, x1:x2].astype(np.int16)
        bb, gg, rr = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2]
        cm = (bb > 155) & (gg > 115) & (rr < 125) & ((bb - rr) > 70)
        col_has = np.sum(cm, axis=0) >= max(1, (y2 - y1) // 2)
        # Measure contiguous blue width from left edge (since HP bar depletes right-to-left)
        idx = np.where(col_has)[0]
        if len(idx) == 0:
            px = 0
        else:
            # Allow tiny 2px spark gap
            end = int(idx[0])
            if end > 8:
                px = 0
            else:
                for c in idx[1:]:
                    if c - end <= 3:
                        end = int(c)
                    else:
                        break
                px = end - int(idx[0]) + 1
        pct = round(100.0 * px / full_w, 1)
        hp_series.append({"frame": fi, "vid_t": float(rows[fi]["vid_t"]), "gt": float(rows[fi]["est_game_t"]), "px": px, "pct": pct})
    cap.release()

    # Summarize every distinct HP plateau (stable >= 3 frames)
    print(f"  Full HP bar width = {full_w}px (x=[{x1}..{x2}], y=[{y1}..{y2}])")
    print("  HP transitions (stable drops/changes):")
    last_reported = None
    for idx_s, rec in enumerate(hp_series):
        # Compute 3-frame median around idx_s to ignore 1-frame flash occlusion
        lo_i = max(0, idx_s - 1)
        hi_i = min(len(hp_series), idx_s + 2)
        med_pct = float(np.median([x["pct"] for x in hp_series[lo_i:hi_i]]))
        if last_reported is None or abs(med_pct - last_reported) >= 5.0:
            print(f"    f={rec['frame']:3d} vid={rec['vid_t']:6.2f}s gt={rec['gt']:7.3f}s  HP={med_pct:5.1f}% (raw px={rec['px']}/{full_w}, est_hp={round(850*med_pct/100)}/850)")
            last_reported = med_pct

    with open(os.path.join(TEL_DIR, "E05b_trago_hp_series.json"), "w", encoding="utf-8") as f:
        json.dump(hp_series, f, indent=2)


def check_e05_ines_departure():
    """Check E05 frames around 96s..100s where Ines leaves (3,0)."""
    rows = load_tel("E05")
    # Find frames with gt in [96.5..100.0]
    f_cands = [int(r["frame"]) for r in rows if r["est_game_t"] and 96.8 <= float(r["est_game_t"]) <= 99.8 and r["mode"] not in ("paused", "paused_sel")]
    if f_cands:
        pick = [f_cands[i] for i in np.linspace(0, len(f_cands) - 1, 9, dtype=int)]
        items = [(fi, f"E05 f={fi} vid={float(rows[fi]['vid_t']):.2f}s gt={rows[fi]['est_game_t']}s") for fi in pick]
        make_sheet("tmp/cc/film/E05/battle.mp4", items, os.path.join(EV_DIR, "E05_97_100s_ines_leave.png"), cols=3, tile_w=640, tile_h=380)


def check_d02_defeat_zoom():
    """Zoom upper defense point (x=380..1220, y=50..460) for D02 f=8610..8755."""
    rows = load_tel("D02")
    frames = [8610, 8722, 8732, 8740, 8745, 8749, 8752, 8754, 8755]
    items = [(fi, f"D02 f={fi} vid={float(rows[fi]['vid_t']):.2f}s gt={rows[fi]['est_game_t']}s") for fi in frames]
    make_sheet("tmp/cc/film/D02/battle.mp4", items, os.path.join(EV_DIR, "D02_defeat_upper_zoom.png"),
               cols=3, tile_w=640, tile_h=360, crop_box=(380, 40, 1220, 460))


def check_water8_fish_and_mountain_zoom():
    """Zoom upper half (x=350..1350, y=40..500) of water8 from 146s to 156.7s."""
    rows = load_tel("water8")
    # Frames tracking mountain (6,0) disappearance (146..150s) and fish intrusion (152..156.7s)
    # Find frames near target gts + dense final frames
    frames = [1915, 1928, 1938, 1944, 1965, 1983, 2027, 2039, 2041, 2042, 2043, 2044]
    items = [(fi, f"water8 f={fi} vid={float(rows[fi]['vid_t']):.2f}s gt={rows[fi]['est_game_t']}s") for fi in frames]
    make_sheet("tmp/cc/water8.mp4", items, os.path.join(EV_DIR, "water8_fish_upper_zoom.png"),
               cols=3, tile_w=640, tile_h=340, crop_box=(350, 35, 1350, 505))


def check_d02_20s_full_diff():
    """Compute pixel-diff heatmap between f=1545 (0/57) and f=1554 (1/57) across the entire board."""
    cap = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
    cap.set(cv2.CAP_PROP_POS_FRAMES, 1545)
    _, a = cap.read()
    cap.set(cv2.CAP_PROP_POS_FRAMES, 1554)
    _, b = cap.read()
    cap.release()
    diff = np.mean(np.abs(b.astype(float) - a.astype(float)), axis=2)
    # Find top changed 40x40 blocks across board (y=110..700, x=200..1450)
    print("\n=== D02 20.0s (f=1545 -> f=1554) top board change regions ===")
    blocks = []
    for y in range(110, 680, 40):
        for x in range(200, 1440, 40):
            score = float(np.mean(diff[y:y+40, x:x+40]))
            blocks.append((score, x, y))
    blocks.sort(reverse=True)
    for sc, x, y in blocks[:10]:
        print(f"  block ({x:4d},{y:3d}) mean_diff={sc:5.1f}")
    # Also save f=1545, f=1552, f=1565, f=1580, f=1600, f=1620 zoomed on (3,2) to see what happens to the enemy after 20.0s
    rows = load_tel("D02")
    items = [(fi, f"D02 f={fi} gt={rows[fi]['est_game_t']}s") for fi in [1545, 1552, 1565, 1585, 1610, 1650]]
    make_sheet("tmp/cc/film/D02/battle.mp4", items, os.path.join(EV_DIR, "D02_20s_post_print_zoom.png"),
               cols=3, tile_w=600, tile_h=440, crop_box=(460, 140, 1060, 580))


if __name__ == "__main__":
    check_e05b_hp_precise()
    check_e05_ines_departure()
    check_d02_defeat_zoom()
    check_water8_fish_and_mountain_zoom()
    check_d02_20s_full_diff()
