"""Read one Wis'adel S3 bar in a 1600×900 recording of 緊急授業, [9,4] facing left."""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np


def read_ammo(frame):
    """Count consecutive lit segments on the left-facing [9,4] S3 bar."""
    if frame.shape[:2] != (900, 1600):
        raise ValueError("1600×900 の通常視点が必要")
    # 青いHPバーを明度の基準にする。停止すると残弾もHPもほぼ半分の輝度。
    blue, green, red = np.median(frame[519:522, 1068:1096], axis=(0, 1))
    if blue < 80 or blue < red * 1.4 or green < red * 1.25:
        return None
    marks = []
    for x in range(1069, 1166, 18):
        b, g, r = np.median(frame[524:528, x:x + 9], axis=(0, 1))
        if r < g or g < b or r - b < blue * .13:
            return None
        marks.append(r - b > blue * .51)
    if marks != sorted(marks, reverse=True):
        return None
    return int(sum(marks))


def changes(readings):
    """Keep the first frame of each one-step decrease, ignoring covered views."""
    previous = 7
    found = {}
    for n, count in readings:
        if count is None or count == previous or (previous == 7 and count != 6):
            continue
        if count != previous - 1:
            raise ValueError(f"F{n} 残弾が {previous} → {count}。映像を再確認")
        found[count] = n
        previous = count
        if count == 0:
            break
    return found


def frames(cap, lo, hi):
    """Yield the original BGR frame and ammo reading over an inclusive interval."""
    if not 0 <= lo <= hi < int(cap.get(cv2.CAP_PROP_FRAME_COUNT)):
        raise ValueError(f"録画範囲を確認してください F{lo}〜F{hi}")
    if not cap.set(cv2.CAP_PROP_POS_FRAMES, lo):
        raise ValueError(f"F{lo} に移動できません")
    for n in range(lo, hi + 1):
        ok, frame = cap.read()
        if not ok:
            raise ValueError(f"F{n} 読み取り失敗")
        yield n, frame, read_ammo(frame)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path)
    parser.add_argument("start", type=int, help="初回S3の直前の録画フレーム")
    parser.add_argument("end", type=int, help="再配置前の最終確認フレーム")
    parser.add_argument("--contact", type=int, help="手動で選んだ影への着弾付近のフレーム")
    args = parser.parse_args()
    if args.contact is not None and not args.start <= args.contact <= args.end:
        parser.error("着弾フレームを指定区間内にしてください")
    cap = cv2.VideoCapture(str(args.movie.resolve(strict=True)))
    try:
        readings = {n: count for n, _, count in frames(cap, args.start, args.end)}
    finally:
        cap.release()
    steps = changes(readings.items())
    if not steps:
        parser.error("残弾6発を確認できません。視点・配置・区間を確認してください")
    print(" / ".join(f"F{n} {count}発" for count, n in steps.items()))
    if args.contact is not None:
        n = args.contact
        count = readings[n]
        valid = n >= steps[6] and n <= steps.get(0, args.end) and count is not None
        print(f"着弾指定 F{n}　" + (f"残り{count}発" if valid else "判読不可"))


if __name__ == "__main__":
    main()
