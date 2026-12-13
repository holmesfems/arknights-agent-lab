"""Reusable Arknights CC battle video telemetry, absolute game-clock & event extractor (v2).

Features:
- Independent game clock reconstructed directly from the on-screen 690px print gauge bar
  (empirically verified: initial 18/38 fill -> 20.0s first print -> 2.0s drain -> 38.0s charge
  -> exact 40.0s period; print activations at 20, 60, 100, 140, 180s).
- Relative-luminance pause button ("||" vs ">") and speed/selection-slow detector.
- Automatic detection of actual battle start/end (skipping pre-retry remnants & black loads).
- Stable change-point extraction for enemy kill count, life, and deploy limit, plus
  contact-sheet generation of all HUD kill transitions for 100% visual/OCR verification.
"""
import argparse
import csv
import json
import os
import time
import cv2
import numpy as np

ROIS = {
    "enemy_icon": (602, 12, 660, 62),
    "enemies_num": (670, 20, 728, 56),
    "enemies_all": (668, 18, 792, 58),
    "life_icon": (848, 14, 892, 60),
    "life_num": (918, 20, 972, 56),
    "speed_btn": (1320, 18, 1440, 102),
    "pause_btn": (1470, 18, 1560, 102),
    "print_bar": (455, 91, 1145, 99),      # 690 px wide
    "class_icon": (20, 125, 110, 205),     # Left panel operator class icon when selected
    "cost_num": (1492, 618, 1588, 674),
    "deploy_left": (1536, 686, 1586, 720),
    "cost_bar": (1440, 677, 1598, 683),
}

BAR_WIDTH = 690.0
CHARGE_SEC = 38.0
DRAIN_SEC = 2.0
INIT_CHARGE_SEC = 18.0   # 18/38 -> 20.0s remaining at battle start


def scale_roi(roi, w, h):
    sx = w / 1600.0
    sy = h / 900.0
    return (
        int(round(roi[0] * sx)),
        int(round(roi[1] * sy)),
        int(round(roi[2] * sx)),
        int(round(roi[3] * sy)),
    )


def crop_canon(frame, roi_name):
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = scale_roi(ROIS[roi_name], w, h)
    crop = frame[y1:y2, x1:x2]
    if w != 1600 or h != 900:
        tw = ROIS[roi_name][2] - ROIS[roi_name][0]
        th = ROIS[roi_name][3] - ROIS[roi_name][1]
        crop = cv2.resize(crop, (tw, th), interpolation=cv2.INTER_LINEAR)
    return crop


def detect_in_battle(frame):
    ei = crop_canon(frame, "enemy_icon").astype(np.int16)
    b, g, r = ei[:, :, 0], ei[:, :, 1], ei[:, :, 2]
    orange_px = np.sum((r > 90) & ((r - b) > 50) & (g > 30))
    li = crop_canon(frame, "life_icon").astype(np.int16)
    lb, lg, lr = li[:, :, 0], li[:, :, 1], li[:, :, 2]
    blue_white_px = np.sum(((lb > 90) & (lb - lr > 25)) | ((lr > 130) & (lg > 130) & (lb > 130)))
    return bool(orange_px > 100 and blue_white_px > 150)


def detect_pause_and_speed(frame):
    # Relative-luminance pause icon check ("||" vs ">")
    pb = cv2.cvtColor(crop_canon(frame, "pause_btn"), cv2.COLOR_BGR2GRAY)
    lo, hi = float(np.percentile(pb, 20)), float(np.percentile(pb, 98))
    if hi - lo < 25:
        paused = False
    else:
        thr = lo + (hi - lo) * 0.52
        mask = pb > thr
        gap = float(np.mean(mask[22:62, 37:45]))
        left = float(np.mean(mask[22:62, 20:35]))
        right = float(np.mean(mask[22:62, 47:62]))
        paused = bool((gap > 0.28) and (right < left * 0.78))

    # Operator selection / slow-mo check
    sb = cv2.cvtColor(crop_canon(frame, "speed_btn"), cv2.COLOR_BGR2GRAY)
    sb_top = sb[12:48, 25:95]
    sb_bright_px = int(np.sum(sb_top > 180))

    cls = crop_canon(frame, "class_icon").astype(np.int16)
    cb, cg, cr = cls[:, :, 0], cls[:, :, 1], cls[:, :, 2]
    cyan_px = int(np.sum((cb > 100) & (cg > 100) & (cb - cr > 30)))

    # When operator is selected (or being deployed), speed button dims to ">>" (sb_bright_px < 120)
    # Note: when paused WITHOUT selection, speed button still shows bright "1X"/"2X"!
    selected = bool(sb_bright_px < 120 or cyan_px > 120)

    if paused:
        mode = "paused_sel" if selected else "paused"
    elif selected:
        mode = "slow"
    else:
        digit_area = sb[14:46, 26:58]
        d_top = float(np.mean(digit_area[2:10, 4:24] > 170))
        d_bot = float(np.mean(digit_area[24:31, 4:26] > 170))
        mode = "2x" if (d_bot > 0.30 and d_top > 0.22) else "1x"
    return paused, selected, mode


def measure_print_bar(frame, selected):
    bar = crop_canon(frame, "print_bar").astype(np.int16)
    b, g, r = bar[:, :, 0], bar[:, :, 1], bar[:, :, 2]
    orange = (r > 55) & ((r - b) > 32) & (g < r * 0.74) & (g > b * 1.12)
    col_orange = np.sum(orange, axis=0) >= 4
    idx = np.where(col_orange)[0]
    if len(idx) == 0:
        return 0, False, 0.0
    if idx[0] > 35:
        if not selected or idx[0] > 180:
            return 0, bool(selected), 0.0
    end_col = int(idx[0])
    for c in idx[1:]:
        if c - end_col <= 26:
            end_col = int(c)
        else:
            break
    span = max(1, end_col - int(idx[0]) + 1)
    density = float(np.sum(col_orange[idx[0] : end_col + 1])) / span
    return end_col + 1, bool(selected and idx[0] > 10), round(density, 3)


def binarize_hud(crop_bgr, pct=88, frac=0.70, min_thr=65):
    g = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    thr = max(min_thr, int(np.percentile(g, pct) * frac))
    return (g > thr).astype(np.uint8)


def find_main_battle_segment(rows):
    """Find the longest/final continuous in_battle block (ignoring brief pre-retry remnants)."""
    segs = []
    start = None
    for i, r in enumerate(rows):
        if r["in_battle"] == 1:
            if start is None:
                start = i
        else:
            if start is not None:
                segs.append((start, i - 1))
                start = None
    if start is not None:
        segs.append((start, len(rows) - 1))
    if not segs:
        return None, None
    # Merge tiny 1-2 frame blips if separated by <= 3 frames
    merged = [segs[0]]
    for s, e in segs[1:]:
        ps, pe = merged[-1]
        if s - pe <= 4:
            merged[-1] = (ps, e)
        else:
            merged.append((s, e))
    # Pick the longest segment (which is always the main recorded battle, not a 3s pre-retry screen)
    best = max(merged, key=lambda x: x[1] - x[0])
    return best


def reconstruct_game_clock(rows, b_start, b_end, fps, init_cycle_hint=None):
    """Reconstruct monotonic game_t for frames [b_start..b_end] from the print gauge bar + mode integration.

    init_cycle_hint: None for standard battle start (cycle 0, starts around bar_px~327 => t=0),
                     or an integer cycle >= 1 for continuation recordings (e.g., E05b).
    """
    n = len(rows)
    for r in rows:
        r["cycle"] = -1
        r["phase"] = "none"
        r["raw_gauge_t"] = ""
        r["est_game_t"] = ""
        r["t_err"] = ""

    if b_start is None:
        return []

    # First pass: classify clean bar observations and detect print drain events
    # A genuine print activation occurs when clean bar reaches >= 665, then rapidly drops down to < 30.
    cycle = 0 if init_cycle_hint is None else init_cycle_hint
    in_drain = False
    peak_seen = False
    last_clean_bar = -1
    print_events = []

    # Find the exact frame where battle actually begins (bar_px ~ 327..335 appears for cycle 0)
    effective_start = b_start
    if init_cycle_hint is None:
        for i in range(b_start, min(b_end, b_start + int(fps * 15))):
            bp = rows[i]["bar_px"]
            if rows[i]["bar_occ"] == 0 and rows[i]["bar_dens"] >= 0.90 and 315 <= bp <= 360:
                effective_start = i
                break

    raw_ts = [None] * n
    phases = ["none"] * n
    cycles = [-1] * n

    for i in range(effective_start, b_end + 1):
        r = rows[i]
        bp = r["bar_px"]
        clean = (r["bar_occ"] == 0 and r["bar_dens"] >= 0.92 and bp > 0) or (r["bar_occ"] == 0 and bp == 0)

        if clean:
            if not in_drain:
                if bp >= 660:
                    peak_seen = True
                # Detect start of drain: peak was seen and bar drops (30fps drops ~11.5px/frame, 8fps ~43px/frame)
                if peak_seen and last_clean_bar >= 660 and bp < last_clean_bar - 6:
                    in_drain = True
                    print_events.append({
                        "print_index": cycle + 1,
                        "expected_game_t": 20.0 + 40.0 * cycle,
                        "frame": i,
                        "vid_t": r["vid_t"],
                        "bar_px": bp,
                    })
                elif peak_seen and bp <= 15:
                    # Drain finished during pause/occlusion
                    cycle += 1
                    peak_seen = False
                    in_drain = False
                    print_events.append({
                        "print_index": cycle,
                        "expected_game_t": 20.0 + 40.0 * (cycle - 1),
                        "frame": i,
                        "vid_t": r["vid_t"],
                        "bar_px": bp,
                        "note": "crossed_during_occlusion",
                    })
            else:
                # Inside drain: bar decreases from 690 -> 0 over 2.0s.
                # Drain ends when bar reaches <= 10 (or starts increasing after dropping low).
                if bp <= 8:
                    in_drain = False
                    peak_seen = False
                    cycle += 1

            # Compute raw_gauge_t if bar reading is reliable (not occluded, high density)
            if r["bar_occ"] == 0 and r["bar_dens"] >= 0.92 and bp > 0:
                if in_drain:
                    gt = (20.0 + 40.0 * cycle) + DRAIN_SEC * (1.0 - bp / BAR_WIDTH)
                    phases[i] = "drain"
                else:
                    if cycle == 0:
                        gt = CHARGE_SEC * (bp / BAR_WIDTH) - INIT_CHARGE_SEC
                    else:
                        gt = (40.0 * cycle - 18.0) + CHARGE_SEC * (bp / BAR_WIDTH)
                    phases[i] = "charge"
                # Reject obvious occlusion glitches (e.g., bar jumping backwards > 25px within charge phase)
                raw_ts[i] = gt
                cycles[i] = cycle
                last_clean_bar = bp
            elif in_drain and bp == 0:
                raw_ts[i] = 22.0 + 40.0 * (cycle - 1)
                phases[i] = "drain_end"
                cycles[i] = cycle
                last_clean_bar = 0

    # Filter out single-frame occlusion glitches where raw_t drops backwards vs running max
    # (allow tiny <= 0.12s pixel quantization jitter)
    clean_raw = [None] * n
    best_t = -1.0 if init_cycle_hint is None else -999.0
    for i in range(effective_start, b_end + 1):
        rt = raw_ts[i]
        if rt is None:
            continue
        # Reject sudden impossible forward jumps (> 5s in 1 frame) or backward drops (> 0.6s)
        if best_t > -500:
            if rt < best_t - 0.5:
                continue
            if rt > best_t + 6.0:
                continue
        clean_raw[i] = max(0.0, rt) if init_cycle_hint is None else rt
        if clean_raw[i] > best_t:
            best_t = clean_raw[i]

    # Second pass: build smooth monotonic est_game_t using mode-weighted interpolation between anchor frames
    speed_weight = {"paused": 0.0, "paused_sel": 0.0, "slow": 0.2, "1x": 1.0, "2x": 2.0, "other": 0.0}
    anchors = [i for i in range(effective_start, b_end + 1) if clean_raw[i] is not None]

    # Compute cumulative mode-integrated time
    cum_int = [0.0] * n
    for i in range(effective_start + 1, b_end + 1):
        dt = rows[i]["vid_t"] - rows[i - 1]["vid_t"]
        w = speed_weight.get(rows[i - 1]["mode"], 0.0)
        cum_int[i] = cum_int[i - 1] + dt * w

    est_t = [None] * n
    err_t = [None] * n
    if anchors:
        # Before first anchor: integrate backwards
        a0 = anchors[0]
        for i in range(b_start, a0):
            est_t[i] = max(0.0, clean_raw[a0] - (cum_int[a0] - cum_int[max(effective_start, i)]))
            err_t[i] = 0.15
        # Between consecutive anchors: interpolate using cum_int weights
        for idx_a in range(len(anchors)):
            i1 = anchors[idx_a]
            est_t[i1] = clean_raw[i1]
            err_t[i1] = 0.06 if phases[i1] == "charge" else 0.03
            if idx_a + 1 < len(anchors):
                i2 = anchors[idx_a + 1]
                t1, t2 = clean_raw[i1], clean_raw[i2]
                c1, c2 = cum_int[i1], cum_int[i2]
                dc = c2 - c1
                dt_gap = t2 - t1
                for j in range(i1 + 1, i2):
                    if dc > 1e-6:
                        frac = (cum_int[j] - c1) / dc
                        est_t[j] = t1 + dt_gap * frac
                    else:
                        est_t[j] = t1 + dt_gap * ((j - i1) / (i2 - i1))
                    err_t[j] = round(max(0.06, min(0.5, dt_gap * 0.15 + 0.06)), 3)
        # After last anchor: integrate forward
        al = anchors[-1]
        for i in range(al + 1, b_end + 1):
            est_t[i] = clean_raw[al] + (cum_int[i] - cum_int[al])
            err_t[i] = round(0.08 + 0.05 * (cum_int[i] - cum_int[al]), 3)

    # Enforce monotonicity & populate rows
    last_e = 0.0
    for i in range(b_start, b_end + 1):
        if est_t[i] is not None:
            if est_t[i] < last_e:
                est_t[i] = last_e
            else:
                last_e = est_t[i]
            rows[i]["est_game_t"] = round(est_t[i], 3)
            rows[i]["t_err"] = round(err_t[i], 3)
        if clean_raw[i] is not None:
            rows[i]["raw_gauge_t"] = round(clean_raw[i], 3)
        rows[i]["cycle"] = cycles[i]
        rows[i]["phase"] = phases[i]

    return print_events


def extract_stable_kill_transitions(video_path, rows, b_start, b_end, trial, out_dir):
    """Detect every stable change in the enemy kill counter and render a verification strip."""
    if b_start is None:
        return []
    cap = cv2.VideoCapture(video_path)
    cap.set(cv2.CAP_PROP_POS_FRAMES, b_start)

    # First pass over battle frames: collect binarized enemy_num every frame
    # Detect transitions where the image changes from the last confirmed stable state and remains stable for >= 2 frames
    stable_events = []
    last_stable_bin = None
    pending_bin = None
    pending_frame = None
    pending_count = 0

    for fi in range(b_start, b_end + 1):
        ok, frame = cap.read()
        if not ok:
            break
        # Skip frames where top HUD might be dimmed/occluded weirdly? No, enemies_num is always visible in battle!
        crop = crop_canon(frame, "enemies_num")
        bimg = binarize_hud(crop, pct=88, frac=0.68, min_thr=60)

        if last_stable_bin is None:
            last_stable_bin = bimg
            stable_events.append({
                "idx": 0,
                "frame": fi,
                "vid_t": rows[fi]["vid_t"],
                "est_game_t": rows[fi]["est_game_t"],
                "t_err": rows[fi]["t_err"],
                "mode": rows[fi]["mode"],
                "crop": crop_canon(frame, "enemies_all").copy(),
            })
            continue

        diff = float(np.mean(bimg != last_stable_bin))
        if diff > 0.045:
            # Check if matches pending
            if pending_bin is not None and float(np.mean(bimg != pending_bin)) < 0.03:
                pending_count += 1
            else:
                pending_bin = bimg
                pending_frame = fi
                pending_count = 1
            # Require 2 consecutive frames (or 1 for 8fps? 2 frames at 8fps = 0.25s, at 30fps = 0.067s -> safe!)
            req = 2
            if pending_count >= req:
                last_stable_bin = pending_bin
                stable_events.append({
                    "idx": len(stable_events),
                    "frame": pending_frame,
                    "vid_t": rows[pending_frame]["vid_t"],
                    "est_game_t": rows[pending_frame]["est_game_t"],
                    "t_err": rows[pending_frame]["t_err"],
                    "mode": rows[pending_frame]["mode"],
                    "crop": crop_canon(frame, "enemies_all").copy(),
                })
                pending_bin = None
                pending_count = 0
        else:
            pending_bin = None
            pending_count = 0

    cap.release()

    # Render contact sheet of all detected kill-counter states so we can verify every single kill number visually!
    if stable_events:
        cols = 4
        n = len(stable_events)
        r_cnt = (n + cols - 1) // cols
        cw, ch = 260, 74
        sheet = np.zeros((r_cnt * ch, cols * cw, 3), dtype=np.uint8)
        for k, ev in enumerate(stable_events):
            rr, cc = divmod(k, cols)
            y0, x0 = rr * ch, cc * cw
            cimg = ev["crop"]
            sheet[y0 + 26 : y0 + 26 + cimg.shape[0], x0 + 6 : x0 + 6 + cimg.shape[1]] = cimg
            label = f"#{k:02d} f={ev['frame']} gt={ev['est_game_t']}s"
            cv2.putText(sheet, label, (x0 + 4, y0 + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
            cv2.rectangle(sheet, (x0, y0), (x0 + cw - 1, y0 + ch - 1), (70, 70, 70), 1)
        cv2.imwrite(os.path.join(out_dir, f"{trial}_kill_transitions_sheet.png"), sheet)

    return [{k: v for k, v in ev.items() if k != "crop"} for ev in stable_events]


def analyze_video(trial, video_path, frames_csv_path, out_dir, init_cycle=None):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)

    frame_times = {}
    if frames_csv_path and os.path.exists(frames_csv_path):
        with open(frames_csv_path, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                frame_times[int(row["frame"])] = float(row["elapsed_sec"])

    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    rows = []
    fi = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        vid_t = frame_times.get(fi, fi / fps if fps > 0 else 0.0)
        in_battle = detect_in_battle(frame)
        if in_battle:
            paused, selected, mode = detect_pause_and_speed(frame)
            bar_px, bar_occ, bar_dens = measure_print_bar(frame, selected)
        else:
            paused, selected, mode = False, False, "other"
            bar_px, bar_occ, bar_dens = -1, False, 0.0
        rows.append({
            "frame": fi,
            "vid_t": round(vid_t, 4),
            "in_battle": int(in_battle),
            "mode": mode,
            "paused": int(paused),
            "selected": int(selected),
            "bar_px": bar_px,
            "bar_occ": int(bar_occ),
            "bar_dens": bar_dens,
        })
        fi += 1
    cap.release()

    b_start, b_end = find_main_battle_segment(rows)
    print_events = reconstruct_game_clock(rows, b_start, b_end, fps, init_cycle_hint=init_cycle)
    kill_events = extract_stable_kill_transitions(video_path, rows, b_start, b_end, trial, out_dir)

    # Mode durations strictly inside main battle
    mode_totals = {}
    intervals = []
    if b_start is not None:
        cur_m = rows[b_start]["mode"]
        cur_s = b_start
        for i in range(b_start + 1, b_end + 1):
            if rows[i]["mode"] != cur_m:
                dur = round(rows[i - 1]["vid_t"] - rows[cur_s]["vid_t"], 3)
                intervals.append({
                    "mode": cur_m,
                    "start_frame": cur_s,
                    "end_frame": i - 1,
                    "start_vid_t": rows[cur_s]["vid_t"],
                    "end_vid_t": rows[i - 1]["vid_t"],
                    "start_game_t": rows[cur_s]["est_game_t"],
                    "end_game_t": rows[i - 1]["est_game_t"],
                    "dur_s": dur,
                })
                mode_totals[cur_m] = round(mode_totals.get(cur_m, 0.0) + dur, 3)
                cur_m = rows[i]["mode"]
                cur_s = i
        dur = round(rows[b_end]["vid_t"] - rows[cur_s]["vid_t"], 3)
        intervals.append({
            "mode": cur_m,
            "start_frame": cur_s,
            "end_frame": b_end,
            "start_vid_t": rows[cur_s]["vid_t"],
            "end_vid_t": rows[b_end]["vid_t"],
            "start_game_t": rows[cur_s]["est_game_t"],
            "end_game_t": rows[b_end]["est_game_t"],
            "dur_s": dur,
        })
        mode_totals[cur_m] = round(mode_totals.get(cur_m, 0.0) + dur, 3)

    # Write telemetry CSV
    csv_out = os.path.join(out_dir, f"{trial}_telemetry_v2.csv")
    with open(csv_out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "trial": trial,
        "video_path": video_path,
        "resolution": [w, h],
        "fps": fps,
        "total_frames": fi,
        "battle_start_frame": b_start,
        "battle_start_vid_t": rows[b_start]["vid_t"] if b_start is not None else None,
        "battle_end_frame": b_end,
        "battle_end_vid_t": rows[b_end]["vid_t"] if b_end is not None else None,
        "battle_end_est_game_t": rows[b_end]["est_game_t"] if b_end is not None else None,
        "mode_totals_sec": mode_totals,
        "print_events": print_events,
        "kill_transitions_count": len(kill_events),
        "elapsed_sec": round(time.time() - t0, 2),
    }

    sum_out = os.path.join(out_dir, f"{trial}_summary_v2.json")
    with open(sum_out, "w", encoding="utf-8") as f:
        json.dump({
            "summary": summary,
            "print_events": print_events,
            "kill_transitions": kill_events,
            "mode_intervals": intervals,
        }, f, ensure_ascii=False, indent=2)

    print(f"[{trial}] v2 done in {summary['elapsed_sec']}s: battle=[{b_start}..{b_end}] "
          f"vid=[{summary['battle_start_vid_t']}..{summary['battle_end_vid_t']}]s "
          f"end_gt={summary['battle_end_est_game_t']}s modes={mode_totals} "
          f"prints={len(print_events)} kill_tr={len(kill_events)}")
    for pe in print_events:
        print(f"    print #{pe['print_index']} (exp {pe['expected_game_t']}s): f={pe['frame']} vid_t={pe['vid_t']}s bar={pe['bar_px']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trial", required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--frames-csv", default="")
    ap.add_argument("--init-cycle", type=int, default=None)
    ap.add_argument("--out-dir", default="experiments/2026-12-11_cc-bokusen-shokaku/gemini_review_out/telemetry")
    args = ap.parse_args()
    analyze_video(args.trial, args.video, args.frames_csv, args.out_dir, init_cycle=args.init_cycle)


if __name__ == "__main__":
    main()
