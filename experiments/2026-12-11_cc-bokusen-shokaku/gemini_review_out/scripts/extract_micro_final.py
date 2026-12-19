"""Final microscopic verification of D02 intruder, water8 fish continuity, and full kill-count alignment."""
import csv
import json
import os
import cv2
import numpy as np

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
TEL_DIR = os.path.join(EXP_DIR, "gemini_review_out", "telemetry")
EV_DIR = os.path.join(EXP_DIR, "gemini_review_out", "evidence")


def load_tel(trial):
    with open(os.path.join(TEL_DIR, f"{trial}_telemetry_v2.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def make_sheet(video_path, items, out_path, cols=3, tile_w=540, tile_h=340, crop_box=None):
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
        resized = cv2.resize(img, (tile_w, tile_h), interpolation=cv2.INTER_CUBIC)
        cv2.rectangle(resized, (0, 0), (tile_w, 26), (0, 0, 0), -1)
        cv2.putText(resized, lbl, (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (0, 255, 255), 1, cv2.LINE_AA)
        rr, cc = divmod(k, cols)
        sheet[rr*tile_h:(rr+1)*tile_h, cc*tile_w:(cc+1)*tile_w] = resized
    cap.release()
    cv2.imwrite(out_path, sheet)
    print(f"Saved {out_path} ({n} frames)")


def main():
    # 1. D02 microscopic zoom on upper defense point (4,-1) and (3,0)-(5,0): x=610..1010, y=45..295
    r_d02 = load_tel("D02")
    d02_fs = [8550, 8600, 8635, 8726, 8736, 8744, 8749, 8752, 8754]
    make_sheet(
        "tmp/cc/film/D02/battle.mp4",
        [(fi, f"D02 f={fi} gt={r_d02[fi]['est_game_t']}s") for fi in d02_fs],
        os.path.join(EV_DIR, "D02_intruder_micro.png"),
        cols=3, tile_w=540, tile_h=340, crop_box=(610, 45, 1010, 295),
    )

    # 2. water8 every non-paused frame from f=2024 to 2044 (tracking exact fish path into (4,-1))
    r_w8 = load_tel("water8")
    w8_fs = [fi for fi in range(2024, 2045) if r_w8[fi]["mode"] not in ("paused", "paused_sel")]
    print("water8 unpaused frames in 2024..2044:", [(fi, r_w8[fi]["est_game_t"], r_w8[fi]["mode"]) for fi in w8_fs])
    # Also include 1983, 1988, 1995 before the pause to see where the fish was!
    w8_pick = [1983, 1988, 1995] + w8_fs[:9]
    make_sheet(
        "tmp/cc/water8.mp4",
        [(fi, f"water8 f={fi} gt={r_w8[fi]['est_game_t']}s") for fi in w8_pick],
        os.path.join(EV_DIR, "water8_intruder_micro.png"),
        cols=3, tile_w=540, tile_h=340, crop_box=(520, 45, 1060, 385),
    )

    # 3. Dump all enemy routes & names from jp-stage.json (for neutral game-data reference)
    with open("tmp/cc/jp-stage.json", encoding="utf-8") as f:
        jp = json.load(f)
    print("\n=== jp-stage.json routes summary (start -> end, motion, waypoints) ===")
    for idx, rt in enumerate(jp.get("routes", [])):
        if not rt:
            continue
        sp = rt["startPosition"]
        ep = rt["endPosition"]
        # Convert ak (row, col) to board (x=col-1, y=6-row)
        sx, sy = sp["col"] - 1, 6 - sp["row"]
        ex, ey = ep["col"] - 1, 6 - ep["row"]
        cps = []
        for cp in rt.get("checkpoints", []):
            tp = cp["type"]
            if tp == "MOVE":
                p = cp["position"]
                cps.append(f"({p['col']-1},{6-p['row']})")
            elif tp == "WAIT_FOR_SECONDS":
                cps.append(f"WAIT({cp['time']}s)")
            elif tp in ("DISAPPEAR", "APPEAR_AT_POS"):
                p = cp["position"]
                cps.append(f"{tp}({p['col']-1},{6-p['row']})")
        print(f"  rt {idx:2d} [{rt['motionMode']:4s}]: ({sx},{sy})->({ex},{ey})  " + " -> ".join(cps[:10]))


if __name__ == "__main__":
    main()
