"""Read only D02 and A04 recordings. No simulation or file output."""
from pathlib import Path
import csv

import cv2
import numpy as np

EXP = Path(__file__).resolve().parents[2]
FILM = EXP.parents[1] / "tmp/cc/film"
D02 = [2669, 2874, 2883, 2892, 3085, 3366, 3373, 3598, 4386, 4458,
       4466, 4553, 4816, 4821, 5172, 5261, 5396, 5448, 5461, 5552,
       5580, 5731, 5762, 5855, 5884, 5914, 5945, 6028, 6059, 6089,
       6120, 6232, 6300, 6335, 6382, 6677, 6680, 6867]
A04 = [5100, 5150, 5220, 5240, 5260, 5340, 5440, 5450, 5500, 5900,
       6050, 6200, 6340, 6530, 6630, 6710, 6870]


def candidates(frame):
    b, g, r = cv2.split(frame[195:510, 545:1120])
    mask = (r > 140) & (r.astype(int)-g > 55) & (g > 45) & (g < 123) & (b < 81)
    comps = cv2.connectedComponentsWithStats(mask.astype(np.uint8))[2]
    return " ".join(f"{x+545},{y+195},{w}" for x, y, w, h, n in comps
                    if w >= 8 and 3 <= h < 8 and n >= 25 and w > h)


def main():
    with (EXP/"gemini_review_out/telemetry/D02_telemetry_v2.csv").open() as f:
        rows = list(csv.DictReader(f))
    extra = [next(int(r["frame"]) for r in rows if float(r["est_game_t"] or 0) >= t
                  and r["paused"] == r["selected"] == "0")
             for t in (81.55, 82, 84.55, 85, 87.55, 88, 90.55, 91, 93.55, 94.65)]
    for label, frames in (("D02", sorted(set(D02+extra))), ("A04", A04)):
        cap = cv2.VideoCapture(str(FILM/label/"battle.mp4"))
        try:
            for idx in frames:
                cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                ok, image = cap.read()
                if not ok:
                    raise ValueError((label, idx))
                t = rows[idx]["est_game_t"] if label == "D02" else "-"
                print(label, idx, t, candidates(image))
        finally:
            cap.release()
    atk = 842*(1+.08+2.75)*.5
    print("Mantra", round(842*1.08*.5), [round(atk*m*n)
                                         for m in (1.60, 1.85) for n in (1, 1.1)])


if __name__ == "__main__":
    main()
