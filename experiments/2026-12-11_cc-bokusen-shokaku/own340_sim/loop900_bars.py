"""Read the blue half-HP bar at the top-right cage in finished MuMu recordings.

A missing bar does not imply the cage was destroyed. Its health may have
been restored, or the camera may have tilted. Use only front-view positives.
"""
import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np
import gauge


def strength(frame, left):
    strip = frame[244:248, left+4:left+49, :3].astype(np.float32)
    b,g,r = np.mean(strip, axis=0).T
    return int(((b > 75) & (b > g * 1.06) & (g > r * 1.25) & (b > r * 1.45)).sum())


def intervals(timestamps, gap=.45):
    spans = []
    for t in timestamps:
        if not spans or t - spans[-1][1] > gap:
            spans.append([t,t])
        else:
            spans[-1][1] = t
    return [(round(a,2),round(b,2)) for a,b in spans if b-a>=.13]


def scan(name, stride):
    cc=Path("../../tmp/cc")
    d=cc/"film"/name
    assert (d/"stop").exists()
    j={r["id"]:r for r in map(json.loads,(d/"index.jsonl").read_text(encoding="utf8").splitlines())}
    if "s83_wait_trag_s3" not in j or "s133b_trag_s3_early" not in j:
        raise ValueError("requires both S3 activations")
    cap=cv2.VideoCapture(str(d/"battle.mp4"),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
    fps=cap.get(cv2.CAP_PROP_FPS)
    if not cap.isOpened() or cap.get(cv2.CAP_PROP_FRAME_WIDTH)!=1600:
        raise ValueError("expected an intact 1600px recording")
    begin=int((j["s83_wait_trag_s3"]["wall_s"]-.3)*fps)
    end=int((j["s133b_trag_s3_early"]["wall_s"]+9)*fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES,begin)
    data=[]
    try:
        for i in range(begin,end):
            if not cap.grab():
                break
            if (i-begin)%stride:
                continue
            ok,f=cap.retrieve()
            if not ok:
                continue
            v=i/fps
            cycle=3 if v < j["s104_pass_140"]["wall_s"] else 4 if v<j["s133b_trag_s3_early"]["wall_s"] else 5
            bar=gauge.read_fill(f[:,:,::-1],cycle)
            data.append((round(v,3),round(bar,2),strength(f,990),strength(f,891)))
    finally:
        cap.release()
    path=cc/"codex920"/f"bar_{name}.csv"
    with path.open("x",encoding="utf8",newline="") as out:
        w=csv.writer(out)
        w.writerow(["video_s","bar","blue7","blue6"])
        w.writerows(data)
    print(name,"n",len(data), "blue(7,0)", intervals([v for v,_,a,b in data if a>=36]),
          "blue(6,0)",intervals([v for v,_,a,b in data if b>=36]),flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("runs",nargs="+")
    cli.add_argument("--stride",type=int,default=5)
    args=cli.parse_args()
    for run in args.runs:
        scan(run,args.stride)
