"""Phase 2 Part 2: Extract 85-105s, 140s-defeat, D02 20s diff, and E05b Tragodia per-frame HP curve."""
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


def pick_frame(rows, target_gt, prefer_unpaused=True):
    cands = []
    for r in rows:
        if not r["est_game_t"]:
            continue
        gt = float(r["est_game_t"])
        d = abs(gt - target_gt)
        if d <= 0.6:
            pen = 0.0
            if prefer_unpaused:
                if r["mode"] == "paused_sel":
                    pen = 0.35
                elif r["mode"] == "paused":
                    pen = 0.18
                elif r["mode"] == "slow":
                    pen = 0.06
            cands.append((d + pen, d, int(r["frame"]), gt, float(r["vid_t"]), r["mode"]))
    if not cands:
        best = min(
            ((abs(float(r["est_game_t"]) - target_gt), int(r["frame"]), float(r["est_game_t"]), float(r["vid_t"]), r["mode"])
             for r in rows if r["est_game_t"]),
            key=lambda x: x[0],
        )
        return (best[0], best[0], best[1], best[2], best[3], best[4])
    cands.sort(key=lambda x: x[0])
    return cands[0]


def make_sheet(video_path, items, out_path, cols=3, tile_w=640, tile_h=360, crop_box=None):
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


def analyze_e05b_trago_hp():
    """Measure Tragodia (4,1) blue HP bar pixel width on every frame of E05b (and late E05)."""
    rows = load_tel("E05b")
    cap = cv2.VideoCapture("tmp/cc/film/E05b/battle.mp4")
    # Locate Tragodia HP bar precisely on frame 50 (1600x900):
    # From E05b_f00460 / zoom, Tragodia stands at (4,1) around x=700..800, y=280..320.
    cap.set(cv2.CAP_PROP_POS_FRAMES, 50)
    ok, f50 = cap.read()
    # Find bright cyan/blue HP bar pixels near (690..815, 285..325)
    roi50 = f50[285:325, 690:815].astype(np.int16)
    b, g, r = roi50[:, :, 0], roi50[:, :, 1], roi50[:, :, 2]
    blue_m = (b > 170) & (g > 120) & (r < 120) & ((b - r) > 80)
    ys = np.where(blue_m.sum(axis=1) > 25)[0] + 285
    print("E05b Tragodia HP bar y-rows at f=50:", ys.tolist())
    if len(ys) > 0:
        y1, y2 = int(ys[0]) - 2, int(ys[-1]) + 3
        xs = np.where(blue_m[ys[0] - 285])[0] + 690
        x1, x2 = int(xs[0]) - 2, int(xs[-1]) + 3
        full_w = int(xs[-1] - xs[0] + 1)
        print(f"Tragodia HP bar box: x=[{x1}..{x2}], y=[{y1}..{y2}], full_width={full_w}px")
    else:
        x1, y1, x2, y2, full_w = 700, 298, 805, 310, 90

    # Scan all frames of E05b
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    hp_log = []
    prev_pct = None
    drops = []
    for fi in range(len(rows)):
        ok, frame = cap.read()
        if not ok:
            break
        if rows[fi]["mode"] in ("paused", "paused_sel"):
            continue
        sub = frame[y1:y2, x1:x2].astype(np.int16)
        bb, gg, rr = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2]
        bm = (bb > 140) & (gg > 100) & ((bb - rr) > 60)
        col_has = np.any(bm, axis=0)
        px = int(np.sum(col_has))
        pct = round(100.0 * px / max(1, full_w), 1)
        hp_log.append((fi, float(rows[fi]["est_game_t"]), px, pct))
        if prev_pct is not None and pct < prev_pct - 6.0:
            drops.append((fi, float(rows[fi]["est_game_t"]), prev_pct, pct, px))
        prev_pct = pct
    cap.release()
    print(f"E05b Tragodia HP drops ({len(drops)}):")
    for d in drops:
        print(f"  f={d[0]:3d} gt={d[1]:.3f}s  {d[2]:5.1f}% -> {d[3]:5.1f}% (px={d[4]}/{full_w})")

    # Save ultra-dense zoomed frames around the actual HP drop frames!
    if drops:
        first_drop = drops[0][0]
        last_drop = drops[-1][0]
        # Pick 12 frames spanning [first_drop-5 .. last_drop+10]
        span_frames = sorted(set(
            [max(0, first_drop - 6), max(0, first_drop - 2), first_drop, first_drop + 2]
            + [d[0] for d in drops]
            + [min(len(rows) - 1, last_drop + 2), min(len(rows) - 1, last_drop + 6)]
        ))
        # Trim or pad to 12 frames
        if len(span_frames) > 12:
            idx = np.linspace(0, len(span_frames) - 1, 12, dtype=int)
            span_frames = [span_frames[i] for i in idx]
        items = [(fi, f"E05b f={fi} gt={rows[fi]['est_game_t']}s") for fi in span_frames]
        make_sheet("tmp/cc/film/E05b/battle.mp4", items, os.path.join(EV_DIR, "E05b_trago_hp_drops_dense.png"),
                   cols=3, tile_w=640, tile_h=440, crop_box=(500, 90, 1100, 500))


def check_d02_print1_diff():
    """Find exact pixel location of the 0->1 kill at D02 f=1545..1555 (~20.0s)."""
    cap = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
    imgs = {}
    for fi in [1535, 1545, 1550, 1552, 1560, 1570]:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        _, imgs[fi] = cap.read()
    cap.release()
    # Save zoomed crops of center-left (x=480..950, y=150..520) across these frames
    rows = load_tel("D02")
    items = [(fi, f"D02 f={fi} gt={rows[fi]['est_game_t']}s") for fi in [1535, 1545, 1548, 1550, 1552, 1560]]
    make_sheet("tmp/cc/film/D02/battle.mp4", items, os.path.join(EV_DIR, "D02_print1_zoom_center.png"),
               cols=3, tile_w=600, tile_h=440, crop_box=(460, 140, 1060, 580))


def extract_85_105_sheets():
    # D02 & E05 & water8 & shadow138 across 85..105s
    gts_b = [85.6, 87.4, 89.0, 94.5, 96.3, 99.6, 100.1, 102.0, 105.4]
    for trial, vpath in [
        ("D02", "tmp/cc/film/D02/battle.mp4"),
        ("E05", "tmp/cc/film/E05/battle.mp4"),
        ("water8", "tmp/cc/water8.mp4"),
        ("shadow138", "tmp/cc/shadow138.mp4"),
    ]:
        rows = load_tel(trial)
        items = []
        for g in gts_b:
            _, _, fi, gt, vt, md = pick_frame(rows, g, prefer_unpaused=(g not in (100.1,)))
            items.append((fi, f"{trial} f={fi} vid={vt:.2f}s gt={gt:.2f}s ({md})"))
        make_sheet(vpath, items, os.path.join(EV_DIR, f"{trial}_85_105s_sheet.png"), cols=3)


def extract_140_defeat_sheets():
    # 1. water8: 140s -> 156.7s defeat (plus ultra-dense 153s -> 156.7s fish tracking!)
    w8_rows = load_tel("water8")
    w8_vid = "tmp/cc/water8.mp4"
    gts_w8_c = [139.8, 140.1, 142.5, 146.0, 149.5, 152.5, 154.5, 155.7, 156.6]
    items = []
    for g in gts_w8_c:
        _, _, fi, gt, vt, md = pick_frame(w8_rows, g, prefer_unpaused=(g not in (140.1, 155.7, 156.6)))
        items.append((fi, f"water8 f={fi} vid={vt:.2f}s gt={gt:.2f}s ({md})"))
    make_sheet(w8_vid, items, os.path.join(EV_DIR, "water8_140_defeat_sheet.png"), cols=3)

    # Dense final frames of water8: f=1990..2046 (8fps -> ~7s of video around 154.5..156.7s)
    # Pick non-paused frames from f=1985 to 2046
    w8_end_frames = [fi for fi in range(1985, 2047) if w8_rows[fi]["mode"] not in ("paused", "paused_sel")]
    # Take up to 12 evenly spaced + always include 2040, 2042, 2043, 2044, 2045
    pick_end = sorted(set(
        [w8_end_frames[i] for i in np.linspace(0, max(0, len(w8_end_frames)-1), 8, dtype=int)]
        + [2038, 2040, 2042, 2043, 2044, 2045]
    ))
    pick_end = [f for f in pick_end if f < len(w8_rows)][:12]
    items_end = [(fi, f"water8 f={fi} vid={float(w8_rows[fi]['vid_t']):.2f}s gt={w8_rows[fi]['est_game_t']}s") for fi in pick_end]
    make_sheet(w8_vid, items_end, os.path.join(EV_DIR, "water8_final_fish_dense.png"), cols=3)

    # 2. shadow138 (seven23): 140s -> 157.4s
    s_rows = load_tel("shadow138")
    s_vid = "tmp/cc/shadow138.mp4"
    gts_s_c = [139.8, 140.1, 143.0, 147.0, 150.5, 152.5, 154.5, 156.3, 157.3]
    items = []
    for g in gts_s_c:
        _, _, fi, gt, vt, md = pick_frame(s_rows, g, prefer_unpaused=(g not in (140.1, 156.3, 157.3)))
        items.append((fi, f"seven23 f={fi} vid={vt:.2f}s gt={gt:.2f}s ({md})"))
    make_sheet(s_vid, items, os.path.join(EV_DIR, "shadow138_140_end_sheet.png"), cols=3)

    # 3. D02: 140s -> 169.4s defeat (overview + dense final 165s -> 169.5s!)
    d_rows = load_tel("D02")
    d_vid = "tmp/cc/film/D02/battle.mp4"
    gts_d_c = [139.8, 140.05, 144.0, 149.0, 151.0, 155.0, 160.5, 165.0, 168.4]
    items = []
    for g in gts_d_c:
        _, _, fi, gt, vt, md = pick_frame(d_rows, g, prefer_unpaused=(g not in (140.05,)))
        items.append((fi, f"D02 f={fi} vid={vt:.2f}s gt={gt:.2f}s ({md})"))
    make_sheet(d_vid, items, os.path.join(EV_DIR, "D02_140_168s_sheet.png"), cols=3)

    # D02 dense final frames: f=8500..8765 (around 166s -> defeat at f=8755/8756)
    d_end = [8550, 8610, 8660, 8710, 8730, 8742, 8748, 8752, 8755]
    items_de = [(fi, f"D02 f={fi} vid={float(d_rows[fi]['vid_t']):.2f}s gt={d_rows[fi]['est_game_t']}s ({d_rows[fi]['mode']})") for fi in d_end]
    make_sheet(d_vid, items_de, os.path.join(EV_DIR, "D02_final_defeat_dense.png"), cols=3)

    # D02 mid-battle cage & nervous impairment around f=6080 (vid~202.67s)
    d_cage = [5990, 6030, 6060, 6080, 6100, 6130]
    items_dc = [(fi, f"D02 f={fi} vid={float(d_rows[fi]['vid_t']):.2f}s gt={d_rows[fi]['est_game_t']}s") for fi in d_cage]
    make_sheet(d_vid, items_dc, os.path.join(EV_DIR, "D02_cage_6080_sheet.png"), cols=3)


if __name__ == "__main__":
    analyze_e05b_trago_hp()
    check_d02_print1_diff()
    extract_85_105_sheets()
    extract_140_defeat_sheets()
