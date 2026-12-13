"""Extract labeled contact sheets & key evidence frames for Phase 2 focus intervals."""
import csv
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


def pick_frame_for_game_t(rows, target_gt, prefer_unpaused=True):
    """Find frame closest to target_gt; optionally prefer unpaused/unselected frames within +/-0.25s."""
    cands = []
    for r in rows:
        gt_s = r["est_game_t"]
        if not gt_s:
            continue
        gt = float(gt_s)
        d = abs(gt - target_gt)
        if d <= 0.45:
            pen = 0.0
            if prefer_unpaused:
                if r["mode"] == "paused_sel":
                    pen = 0.30
                elif r["mode"] == "paused":
                    pen = 0.15
                elif r["mode"] == "slow":
                    pen = 0.05
            cands.append((d + pen, d, int(r["frame"]), gt, float(r["vid_t"]), r["mode"]))
    if not cands:
        # Fallback: nearest overall
        best = None
        for r in rows:
            if not r["est_game_t"]:
                continue
            d = abs(float(r["est_game_t"]) - target_gt)
            if best is None or d < best[0]:
                best = (d, d, int(r["frame"]), float(r["est_game_t"]), float(r["vid_t"]), r["mode"])
        return best
    cands.sort(key=lambda x: x[0])
    return cands[0]


def make_sheet(video_path, items, out_path, cols=3, tile_w=640, tile_h=360, crop_box=None):
    """items: list of (frame_idx, label_str). Saves contact sheet."""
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
        # Label banner
        cv2.rectangle(resized, (0, 0), (tile_w, 26), (0, 0, 0), -1)
        cv2.putText(resized, lbl, (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1, cv2.LINE_AA)
        rr, cc = divmod(k, cols)
        sheet[rr*tile_h:(rr+1)*tile_h, cc*tile_w:(cc+1)*tile_w] = resized
    cap.release()
    cv2.imwrite(out_path, sheet)
    print(f"Saved {out_path} ({n} frames)")


def save_single_frames(video_path, frame_specs, out_subdir):
    d = os.path.join(EV_DIR, out_subdir)
    os.makedirs(d, exist_ok=True)
    cap = cv2.VideoCapture(video_path)
    for fi, fname in frame_specs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, img = cap.read()
        if ok:
            cv2.imwrite(os.path.join(d, fname), img)
    cap.release()


def run_phase2_part1():
    # 1. D02 Phase 2A: 0..45s key moments (30fps crisp 1600x900!)
    d02_rows = load_tel("D02")
    d02_vid = "tmp/cc/film/D02/battle.mp4"
    # Key game times in 0..45s:
    # 0.5, 3.5, 8.5, 13.0, 16.5, 19.6, 20.05 (print1 + 0->1!), 21.5, 25.5, 30.5, 33.5, 35.4 (1->2), 38.6 (2->3), 41.5, 42.9 (3->6!), 44.5
    gts_a = [0.6, 3.6, 8.5, 13.0, 16.5, 19.6, 20.03, 21.5, 25.5, 30.5, 34.5, 35.44, 38.58, 41.5, 42.93, 44.5]
    items_d02_a = []
    for g in gts_a:
        res = pick_frame_for_game_t(d02_rows, g, prefer_unpaused=(g not in (20.03, 35.44, 38.58, 42.93)))
        _, _, fi, gt, vt, md = res
        items_d02_a.append((fi, f"D02 f={fi} vid={vt:.2f}s gt={gt:.2f}s ({md})"))
    make_sheet(d02_vid, items_d02_a[:9], os.path.join(EV_DIR, "D02_0_25s_sheet.png"), cols=3)
    make_sheet(d02_vid, items_d02_a[9:], os.path.join(EV_DIR, "D02_25_45s_sheet.png"), cols=3)

    # 2. Close-up of D02 print#1 (0->1 kill) and 3->6 multi-kill
    # Around f=1552 (20.03s) and f=2628 (42.93s)
    p1_frames = [(fi, f"D02 f={fi} gt={d02_rows[fi]['est_game_t']}s") for fi in [1545, 1548, 1550, 1551, 1552, 1555]]
    make_sheet(d02_vid, p1_frames, os.path.join(EV_DIR, "D02_print1_0to1_closeup.png"), cols=3)
    mk_frames = [(fi, f"D02 f={fi} gt={d02_rows[fi]['est_game_t']}s") for fi in [2610, 2618, 2624, 2627, 2628, 2635]]
    make_sheet(d02_vid, mk_frames, os.path.join(EV_DIR, "D02_42s_3to6_closeup.png"), cols=3)

    # 3. water8 Phase 2A comparison (key moments in 0..45s: deployment diff, 20s print, 35s, 38.5s, 42.8s)
    w8_rows = load_tel("water8")
    w8_vid = "tmp/cc/water8.mp4"
    gts_w8 = [0.6, 3.6, 13.0, 19.6, 20.09, 30.5, 35.27, 38.52, 42.76]
    items_w8_a = []
    for g in gts_w8:
        res = pick_frame_for_game_t(w8_rows, g, prefer_unpaused=(g not in (20.09, 35.27, 38.52, 42.76)))
        _, _, fi, gt, vt, md = res
        items_w8_a.append((fi, f"water8 f={fi} vid={vt:.2f}s gt={gt:.2f}s ({md})"))
    make_sheet(w8_vid, items_w8_a, os.path.join(EV_DIR, "water8_0_45s_sheet.png"), cols=3)

    # 4. E05b: Tragodia death sequence (frames 250..500, plus zoomed crop around Tragodia (4,1) & center)
    e5b_rows = load_tel("E05b")
    e5b_vid = "tmp/cc/film/E05b/battle.mp4"
    # Scan E05b every 25 frames from 220 to 495 (and dense around 410..475)
    e5b_items = [(fi, f"E05b f={fi} vid={float(e5b_rows[fi]['vid_t']):.2f}s gt={e5b_rows[fi]['est_game_t']}s")
                 for fi in [240, 294, 340, 380, 410, 430, 445, 455, 465]]
    make_sheet(e5b_vid, e5b_items, os.path.join(EV_DIR, "E05b_trago_death_full.png"), cols=3)
    # Zoomed crop around Tragodia (4,1) and attacking enemies (x=480..1120, y=100..540)
    e5b_zoom = [(fi, f"E05b f={fi} gt={e5b_rows[fi]['est_game_t']}s")
                for fi in [360, 385, 405, 420, 435, 445, 452, 458, 464]]
    make_sheet(e5b_vid, e5b_zoom, os.path.join(EV_DIR, "E05b_trago_death_zoom.png"), cols=3, crop_box=(480, 100, 1120, 540))


if __name__ == "__main__":
    run_phase2_part1()
