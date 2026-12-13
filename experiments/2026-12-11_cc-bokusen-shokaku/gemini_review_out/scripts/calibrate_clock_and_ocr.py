"""Measure exact print gauge speed (px/sec during pure 1x) and verify battle start/end frames."""
import csv
import os
import cv2
import numpy as np

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
TEL_DIR = os.path.join(EXP_DIR, "gemini_review_out", "telemetry")
CAL_DIR = os.path.join(EXP_DIR, "gemini_review_out", "calibration")


def test_relative_pause_detector():
    imgs = [
        ("E05b_run_1x", "E05b_f00460.png"),
        ("D02_pause_sel", "D02_f01500.png"),
        ("E05_run_sel", "E05_f05487.png"),
        ("water8_pause_1x", "water8_f00400.png"),
        ("water8_run_1x", "water8_f02044.png"),
        ("shadow138_pause", "shadow138_f02142.png"),
    ]
    print("=== Relative-threshold pause detector test ===")
    for name, fn in imgs:
        im = cv2.imread(os.path.join(EXP_DIR, "gemini_review_out", "samples", fn))
        if im.shape[1] != 1600:
            im = cv2.resize(im, (1600, 900))
        pb = cv2.cvtColor(im[18:102, 1470:1560], cv2.COLOR_BGR2GRAY)
        lo, hi = float(np.percentile(pb, 20)), float(np.percentile(pb, 98))
        thr = lo + (hi - lo) * 0.52
        mask = pb > thr
        # Inside 90x84: "||" has gap at x=37..44, bars at x=21..34 and x=47..60
        # ">" (play triangle) has solid fill at x=37..44 and drops off at x=50..62
        gap = float(np.mean(mask[22:62, 37:45]))
        left = float(np.mean(mask[22:62, 20:35]))
        right = float(np.mean(mask[22:62, 47:62]))
        paused = (gap > 0.30) and (right < left * 0.75)
        print(f"  {name:18s}: lo={lo:5.1f} hi={hi:5.1f} left={left:.2f} gap={gap:.2f} right={right:.2f} -> paused={paused}")


def measure_pure_1x_bar_rate():
    # Use D02 (30fps) pure continuous 1x runs where bar_px increases smoothly
    p = os.path.join(TEL_DIR, "D02_frames_telemetry.csv")
    with open(p, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    print("\n=== D02 pure 1x print-bar slope & cycle transitions ===")
    # Find contiguous segments where mode == '1x', bar_occ == 0, bar_dens >= 0.95, and bar_px is monotonically non-decreasing
    seg = []
    segs = []
    for r in rows:
        bp = int(r["bar_px"])
        t = float(r["vid_t"])
        if int(r["in_battle"]) == 1 and r["mode"] == "1x" and int(r["bar_occ"]) == 0 and float(r["bar_dens"]) >= 0.95 and 30 <= bp <= 660:
            if seg and (bp < seg[-1][1] - 5 or t - seg[-1][0] > 0.2):
                if len(seg) >= 60:
                    segs.append(seg)
                seg = []
            seg.append((t, bp, int(r["frame"])))
        else:
            if len(seg) >= 60:
                segs.append(seg)
            seg = []
    if len(seg) >= 60:
        segs.append(seg)

    rates = []
    for s in segs:
        dt = s[-1][0] - s[0][0]
        db = s[-1][1] - s[0][1]
        if dt >= 2.0 and db > 10:
            rate = db / dt
            rates.append(rate)
            print(f"  f=[{s[0][2]:4d}..{s[-1][2]:4d}] vid_t=[{s[0][0]:6.2f}..{s[-1][0]:6.2f}] dt={dt:5.2f}s bar=[{s[0][1]:3d}->{s[-1][1]:3d}] rate={rate:6.3f} px/s (690/rate={690/rate:5.2f}s)")
    if rates:
        med = float(np.median(rates))
        print(f"  ==> MEDIAN rate = {med:.4f} px/s  ==> full 690px duration = {690.0/med:.3f} s")

    # Inspect around each print bar peak (>660 -> drop -> restart from >0) in D02
    print("\n=== D02 print-bar peak & reset detail ===")
    cap = cv2.VideoCapture("tmp/cc/film/D02/battle.mp4")
    # Print frames around each peak > 670
    in_peak = False
    peak_starts = []
    for i, r in enumerate(rows):
        bp = int(r["bar_px"])
        if bp >= 675 and float(r["bar_dens"]) >= 0.95 and not in_peak:
            in_peak = True
            peak_starts.append(i)
        elif bp < 200 and bp >= 0 and float(r["bar_dens"]) >= 0.95:
            in_peak = False
    for ps in peak_starts:
        print(f"  --- Peak around frame {ps} (vid_t={float(rows[ps]['vid_t']):.2f}s) ---")
        for j in range(max(0, ps - 5), min(len(rows), ps + 120), 5):
            r = rows[j]
            print(f"    f={int(r['frame']):4d} t={float(r['vid_t']):6.2f}s mode={r['mode']:4s} bar={int(r['bar_px']):3d} dens={float(r['bar_dens']):.2f}")
    cap.release()


def check_d02_start():
    # Inspect D02 frames 0..600 every 50 frames to see what happens before game_t=0
    p = os.path.join(TEL_DIR, "D02_frames_telemetry.csv")
    with open(p, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print("\n=== D02 opening frames (0..600) ===")
    for j in range(0, 600, 30):
        r = rows[j]
        print(f"  f={int(r['frame']):4d} t={float(r['vid_t']):6.2f}s inb={r['in_battle']} mode={r['mode']:5s} bar={int(r['bar_px']):3d}")


if __name__ == "__main__":
    test_relative_pause_detector()
    measure_pure_1x_bar_rate()
    check_d02_start()
