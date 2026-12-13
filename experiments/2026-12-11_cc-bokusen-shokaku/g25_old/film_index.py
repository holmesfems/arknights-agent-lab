"""Validate raw attempt files and make a local, seekable material log."""

import argparse
import csv
import json

import cv2
from seven_stage import CACHE, read


def inspect(folder):
    meta = read(folder / "battle.meta.json")
    rows = [
        json.loads(line)
        for line in (folder / "index.jsonl").read_text(encoding="utf8").splitlines()
    ]
    if not rows:
        raise ValueError("no executed steps")
    cap = cv2.VideoCapture(str(folder / "battle.mp4"))
    try:
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0 or n != meta["written"] or not n or meta["writer_error"]:
            raise RuntimeError("incomplete capture")
        for idx in [0, n // 2, n - 1]:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, img = cap.read()
            if not ok or [img.shape[1], img.shape[0]] != meta["size"]:
                raise RuntimeError(f"frame {idx} not readable")
    finally:
        cap.release()
    deploys = [r["id"] for r in rows if r["op"] == "deploy" and not r.get("error")]
    with (folder / "cuts.csv").open("w", encoding="utf-8-sig", newline="") as file:
        out = csv.writer(file)
        out.writerow(["録画秒目安", "戦闘秒", "操作", "撃破", "コスト", "残枠", "判定"])
        for r in rows:
            out.writerow(
                [
                    r["wall_s"],
                    r["game_t"],
                    r["id"],
                    (r.get("enemies") or [""])[0],
                    r.get("cost"),
                    r.get("deploy_left"),
                    r.get("error", ""),
                ]
            )
    return dict(
        name=folder.name,
        frames=n,
        fps=fps,
        duration=round(n / fps, 2),
        size=meta["size"],
        dropped=meta["dropped"],
        deploy_steps=deploys,
        last=rows[-1],
        peak=max((r.get("enemies") or [0])[0] for r in rows),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    for name in args.names:
        print(json.dumps(inspect(CACHE / "film" / name), ensure_ascii=False))
