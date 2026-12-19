"""Calibrate HUD ROIs, print gauge bar coordinates, and board homography on 1600x900 reference frames."""
import os
import cv2
import numpy as np

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
SAMPLES_DIR = os.path.join(EXP_DIR, "gemini_review_out", "samples")
CAL_DIR = os.path.join(EXP_DIR, "gemini_review_out", "calibration")
os.makedirs(CAL_DIR, exist_ok=True)


def inspect_print_bar():
    # Use E05b_f00460.png (1600x900, clean unpaused, bar ~40% filled) and water8_f02044.png (800x450 -> upscaled 2x)
    img = cv2.imread(os.path.join(SAMPLES_DIR, "E05b_f00460.png"))
    H, W = img.shape[:2]
    print(f"Reference image size: {W}x{H}")

    # Search for the orange print gauge bar in y in [70..130], x in [400..1200]
    # Orange in BGR has high R, medium G, low B
    roi = img[70:130, 400:1200]
    b, g, r = roi[:, :, 0].astype(int), roi[:, :, 1].astype(int), roi[:, :, 2].astype(int)
    orange_mask = (r > 150) & (g > 40) & (g < 140) & (b < 80) & ((r - b) > 90)
    row_counts = orange_mask.sum(axis=1)
    best_rows = np.where(row_counts > 50)[0] + 70
    print("Orange bar y-rows:", best_rows.tolist(), "counts:", row_counts[row_counts > 50].tolist())
    if len(best_rows) > 0:
        ym = int(np.median(best_rows))
        cols = np.where(orange_mask[ym - 70])[0] + 400
        print(f"At y={ym}: orange x from {cols[0]} to {cols[-1]} (width={cols[-1]-cols[0]+1})")

    # Also check shadow138_f02142.png (800x450 -> 1600x900) and D02_f04500.png
    for fn in ["D02_f04500.png", "D02_f08000.png", "E05_f01500.png", "E05_f03500.png", "water8_f02044.png", "shadow138_f02142.png"]:
        p = os.path.join(SAMPLES_DIR, fn)
        im = cv2.imread(p)
        if im.shape[1] != 1600:
            im = cv2.resize(im, (1600, 900), interpolation=cv2.INTER_NEAREST)
        r2 = im[80:115, 420:1180]
        b2, g2, rr2 = r2[:, :, 0].astype(int), r2[:, :, 1].astype(int), r2[:, :, 2].astype(int)
        om = (rr2 > 130) & (g2 > 30) & (g2 < 145) & (b2 < 85) & ((rr2 - b2) > 70)
        rc = om.sum(axis=1)
        if rc.max() > 20:
            by = int(np.argmax(rc)) + 80
            cs = np.where(om[by - 80])[0] + 420
            print(f"  {fn:22s}: y={by}, x=[{cs[0]}..{cs[-1]}], len={cs[-1]-cs[0]+1}")
        else:
            print(f"  {fn:22s}: no orange bar (max row px={rc.max()})")

    # Draw diagnostic crop of top HUD, right HUD, and print gauge with pixel grid
    vis = img.copy()
    # Mark candidate ROIs (normalized to 1600x900)
    rois = {
        "enemies": (665, 18, 795, 58),
        "life": (890, 18, 995, 58),
        "speed": (1315, 15, 1445, 108),
        "pause_btn": (1465, 15, 1565, 108),
        "print_bar": (450, 82, 1150, 110),
        "cost": (1440, 615, 1595, 680),
        "deploy_left": (1535, 680, 1595, 725),
        "cost_bar": (1440, 675, 1600, 688),
        "pause_banner": (590, 355, 1010, 465),
    }
    for name, (x1, y1, x2, y2) in rois.items():
        cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(vis, name, (x1, max(14, y1 - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)

    # Also find the dark background track of the print bar at y=92..100
    cv2.imwrite(os.path.join(CAL_DIR, "roi_overlay.png"), vis)
    # Save zoomed print bar track from E05b_f00460.png
    bar_crop = img[70:125, 430:1170].copy()
    for x in range(0, bar_crop.shape[1], 50):
        cv2.line(bar_crop, (x, 0), (x, 12), (0, 255, 255), 1)
        cv2.putText(bar_crop, str(430 + x), (x + 2, 11), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
    cv2.imwrite(os.path.join(CAL_DIR, "print_bar_zoom.png"), bar_crop)
    print("Saved roi_overlay.png and print_bar_zoom.png")


if __name__ == "__main__":
    inspect_print_bar()
