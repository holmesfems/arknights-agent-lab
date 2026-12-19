"""Offline water8 cue extraction. Coordinates refer to 800x450 frames."""
import csv
import json
from pathlib import Path
import sys


def clusters(rows):
    series = []
    for frame, t, count in rows:
        if count < 400:
            continue
        if not series or frame > series[-1][-1][0]+1:
            series.append([])
        series[-1].append((frame, t, count))
    return [s for s in series if len(s) >= 2]


def collect():
    import cv2
    import numpy as np
    with Path("gemini_review_out/telemetry/water8_telemetry_v2.csv").open() as stream:
        frames = [r for r in csv.DictReader(stream) if r["est_game_t"] and
                  60 < float(r["est_game_t"]) < 82 and r["paused"] == "0"]
    cap = cv2.VideoCapture("../../tmp/cc/water8.mp4")
    rows = []
    try:
        cap.set(1, int(frames[0]["frame"]))
        for row in frames:
            i = int(row["frame"])
            while int(cap.get(1)) < i:
                if not cap.grab():
                    raise EOFError(i)
            ok, image = cap.read()
            if not ok or image.shape[:2] != (450, 800):
                raise ValueError(i)
            b,g,r = cv2.split(image[49:97,458:503].astype(np.int16))
            rows.append((i, float(row["est_game_t"]), int(((b-r>30)&(g-r>15)&(b>90)).sum())))
    finally:
        cap.release()
    return clusters(rows)


if __name__ == "__main__":
    print(json.dumps(collect()))
    from collections import Counter
    for path in sys.argv[1:]:
        data = json.loads(Path(path).read_text("utf8"))
        if data["chart"] != "water8":
            raise ValueError(data["chart"])
        outcomes = Counter()
        for sample in data["samples"]:
            upper, = {key for key,t,name in sample["blocks"] if name == "彷徨の檻@6,0" and t < 60}
            times = tuple(round(t, 2) for key,t,p,keep in sample["cancels"] if key == upper and 60 < t < 82)
            outcomes[times, round(dict(sample["kills"])[upper], 2),
                     tuple((t,k,dp) for t,obs,k,dp in sample["hud"] if 84 < t < 91)] += 1
        print(data["mode"], outcomes)
