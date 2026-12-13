"""Inspect raw telemetry CSVs to calibrate exact print-bar rate, cycle length, pause/speed detection, and HUD OCR."""
import csv
import os
import cv2
import numpy as np

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
TEL_DIR = os.path.join(EXP_DIR, "gemini_review_out", "telemetry")
SAMPLES_DIR = os.path.join(EXP_DIR, "gemini_review_out", "samples")


def check_pause_and_speed_crops():
    # Compare paused vs running pause_btn and speed_btn
    imgs = {
        "E05b_run_1x": os.path.join(SAMPLES_DIR, "E05b_f00460.png"),
        "D02_pause_sel": os.path.join(SAMPLES_DIR, "D02_f01500.png"),
        "E05_run_sel": os.path.join(SAMPLES_DIR, "E05_f05487.png"),
        "water8_pause_1x": os.path.join(SAMPLES_DIR, "water8_f00400.png"),
        "water8_run_1x": os.path.join(SAMPLES_DIR, "water8_f02044.png"),
    }
    print("=== Pause button & Speed button brightness diagnostics ===")
    for k, p in imgs.items():
        im = cv2.imread(p)
        if im.shape[1] != 1600:
            im = cv2.resize(im, (1600, 900))
        pb = cv2.cvtColor(im[18:102, 1470:1560], cv2.COLOR_BGR2GRAY)
        # Print column profile of bright pixels (>140) across x=0..90 in 10-px bins
        prof = [round(float(np.mean(pb[20:65, x:x+9] > 140)), 2) for x in range(0, 90, 9)]
        # Also check "PAUSE" banner brightness in center (y=360..440, x=600..1000)
        sb = cv2.cvtColor(im[18:102, 1320:1440], cv2.COLOR_BGR2GRAY)
        sb_max = int(sb.max())
        sb_bright = int(np.sum(sb > 180))
        print(f"  {k:16s}: pb_cols(9px)={prof}  sb_max={sb_max} sb_bright={sb_bright}")


def inspect_bar_curve(trial):
    p = os.path.join(TEL_DIR, f"{trial}_frames_telemetry.csv")
    with open(p, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"\n=== Print bar progression sample: {trial} ({len(rows)} frames) ===")
    # Print every ~5 seconds (or transitions)
    last_t = -999
    prev_bp = -1
    for r in rows:
        t = float(r["vid_t"])
        bp = int(r["bar_px"])
        inb = int(r["in_battle"])
        if not inb:
            continue
        # Detect sharp drop or print every 8s
        if (prev_bp > 550 and bp < 150 and bp >= 0) or (t - last_t >= 8.0):
            print(f"  f={int(r['frame']):5d} vid_t={t:7.2f}s bar_px={bp:4d} occ={r['bar_occ']} dens={float(r['bar_dens']):.2f} mode={r['mode']}")
            last_t = t
        if bp > 0 and float(r["bar_dens"]) > 0.7:
            prev_bp = bp


if __name__ == "__main__":
    check_pause_and_speed_crops()
    for tr in ["D02", "E05", "water8", "shadow138"]:
        inspect_bar_curve(tr)
