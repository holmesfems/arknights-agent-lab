"""Final ultra-dense zoom sheets for the 3 decisive events in Phase 2."""
import csv
import os
import cv2
import numpy as np

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
TEL_DIR = os.path.join(EXP_DIR, "gemini_review_out", "telemetry")
EV_DIR = os.path.join(EXP_DIR, "gemini_review_out", "evidence")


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


def main():
    # 1. E05b Tragodia one-shot: f=444..462 (2-frame step) around (3,0)-(5,2)
    r_e5b = load_tel("E05b")
    f_e5b = [444, 448, 451, 454, 456, 458, 459, 460, 462]
    make_sheet(
        "tmp/cc/film/E05b/battle.mp4",
        [(fi, f"E05b f={fi} vid={float(r_e5b[fi]['vid_t']):.2f}s gt={r_e5b[fi]['est_game_t']}s") for fi in f_e5b],
        os.path.join(EV_DIR, "E05b_trago_oneshot_f444_462.png"),
        cols=3, tile_w=640, tile_h=420, crop_box=(540, 80, 1060, 420),
    )

    # 2. D02 defeat intruder tracking: f=8380..8755 (162s -> 169.37s) focused on upper center (3,0)-(6,1) + blue box (4,-1)
    r_d02 = load_tel("D02")
    f_d02 = [8380, 8450, 8520, 8590, 8640, 8728, 8742, 8750, 8754]
    make_sheet(
        "tmp/cc/film/D02/battle.mp4",
        [(fi, f"D02 f={fi} vid={float(r_d02[fi]['vid_t']):.2f}s gt={r_d02[fi]['est_game_t']}s") for fi in f_d02],
        os.path.join(EV_DIR, "D02_defeat_intruder_track.png"),
        cols=3, tile_w=640, tile_h=380, crop_box=(500, 45, 1140, 425),
    )

    # 3. water8 fish intruder + mountain disappearance:
    # Part A: mountain (6,0) disappearance f=1920..1946
    # Part B: fish intruder f=2018..2044
    r_w8 = load_tel("water8")
    f_w8_m = [1915, 1922, 1926, 1930, 1934, 1942]
    make_sheet(
        "tmp/cc/water8.mp4",
        [(fi, f"water8 f={fi} vid={float(r_w8[fi]['vid_t']):.2f}s gt={r_w8[fi]['est_game_t']}s") for fi in f_w8_m],
        os.path.join(EV_DIR, "water8_mountain_loss_zoom.png"),
        cols=3, tile_w=640, tile_h=380, crop_box=(760, 60, 1380, 430),
    )
    f_w8_f = [2016, 2022, 2027, 2033, 2038, 2040, 2042, 2043, 2044]
    make_sheet(
        "tmp/cc/water8.mp4",
        [(fi, f"water8 f={fi} vid={float(r_w8[fi]['vid_t']):.2f}s gt={r_w8[fi]['est_game_t']}s") for fi in f_w8_f],
        os.path.join(EV_DIR, "water8_fish_intruder_track.png"),
        cols=3, tile_w=640, tile_h=380, crop_box=(480, 45, 1120, 425),
    )


if __name__ == "__main__":
    main()
