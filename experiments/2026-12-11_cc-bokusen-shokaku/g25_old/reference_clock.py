"""Estimate game seconds in the two uncut 30 fps Bilibili battle recordings.

The red bar fills over 38 seconds and empties over 2. Follow the cheapest
monotone trajectory through noisy observations, including pauses and 2x.
This calibration is for the 1280x720 CN HUD, not MuMu's JP HUD.
"""
import argparse
from pathlib import Path

import cv2
import numpy as np


def samples(path, left, end):
    video = cv2.VideoCapture(str(path))
    try:
        if not video.isOpened():
            raise FileNotFoundError(path)
        fps = video.get(cv2.CAP_PROP_FPS)
        if abs(fps - 30) > .05 or (video.get(3), video.get(4)) != (1280, 720):
            raise ValueError("expected 1280x720 at 30 fps")
        rows = []
        for i in range(round(end * fps)):
            if not video.grab():
                break
            if i % 3:
                continue
            ok, frame = video.retrieve()
            if not ok:
                raise ValueError(f"frame {i} unreadable")
            p = frame[65:70, left:left+500].astype(float)
            red = ((p[:,:,2] - p[:,:,0] > 50) & (p[:,:,2] > 70)).mean(0)
            score = np.r_[0, np.cumsum(2 * red - 1)]
            x = score.argmax()
            rows.append((i/fps, x, score[x]))
        return np.asarray(rows)
    finally:
        video.release()


def fit(rows, start):
    if not len(rows) or rows[-1,0] < start:
        raise ValueError("recording ends before battle")
    phase = (np.arange(3 * len(rows) + 1) / 10 + 18) % 40
    pixels = np.minimum(phase/38, (40-phase)/2) * 500
    cost = np.full(len(phase), np.inf)
    cost[0] = 0
    back = np.zeros((len(rows), len(cost)), dtype=np.uint8)
    for i, (time, x, score) in enumerate(rows):
        if time < start:
            continue
        # Per 100 ms of footage allow 0, 1, 2 or occasionally 3 game ticks.
        options = np.stack([cost, np.r_[np.inf, cost[:-1]] + .05,
                            np.r_[np.inf, np.inf, cost[:-2]],
                            np.r_[np.inf, np.inf, np.inf, cost[:-3]] + .85])
        back[i] = options.argmin(0)
        loss = np.minimum(3, np.abs(pixels-x)/4)
        cost = options.min(0) + loss * (.1 if not score else 1)
    index = int(cost.argmin())
    times = np.empty(len(rows))
    for i in reversed(range(len(rows))):
        times[i] = index / 10
        index -= int(back[i,index])
    return times


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--team", choices=[6, 7], type=int, required=True)
    args = parser.parse_args()
    left, start, end = {6: (390, 11, 395), 7: (386, 8.8, 390)}[args.team]
    data = samples(args.video, left, end)
    np.savetxt(args.output, np.c_[data, fit(data, start)], delimiter=",",
               header="video_seconds,fill_pixels,score,game_seconds", fmt="%.3f")
