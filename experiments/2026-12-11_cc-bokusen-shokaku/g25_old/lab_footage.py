"""Read only historical videos. Save reproducible timestamps for editing and validation."""

import csv
from pathlib import Path
import cv2
import gauge
from seven_stage import CACHE

MARKS = [
    ("water8", 2024, 154.76, "イネス再配置後"),
    ("water8", 2035, 155.05, "直近の操作ログ 23/57"),
    ("water8", 2042, None, "録画の表示は24/57"),
    ("water8", 2044, None, "上の防衛地点に魚、別の魚も右側に残る"),
    ("water8", 2046, None, "戦闘画面消失"),
    ("shadow138", 2142, 157.09, "23/57 財の札が残る"),
    ("film/E05/battle", 5487, None, "トラゴーディア選択中 HP850/850"),
    ("film/E05b/battle", 460, None, "HPバー消失付近"),
    ("film/D02/battle", 6080, None, "中央の檻と神経損傷"),
]


def table():
    for label, i, expected, note in MARKS:
        path = CACHE / (label + ".mp4")
        cap = cv2.VideoCapture(str(path))
        try:
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, frame = cap.read()
            if not ok:
                raise ValueError(f"missing frame {path} {i}")
            rate = cap.get(cv2.CAP_PROP_FPS)
            t = None
            if label in ("water8", "shadow138") and i != 2046:
                t = round(float(gauge.read_fill(frame[:, :, ::-1], 4)), 3)
            yield (
                label,
                i,
                round(i / rate, 3),
                t,
                expected,
                round(t - expected, 3) if expected else None,
                note,
            )
        finally:
            cap.release()


if __name__ == "__main__":
    rows = list(table())
    with (
        Path(__file__)
        .with_name("footage.csv")
        .open("w", encoding="utf-8-sig", newline="") as f
    ):
        w = csv.writer(f)
        w.writerow(
            [
                "tmp/cc 以下の動画（拡張子省略）",
                "フレーム（0基準）",
                "動画秒",
                "ゲージ秒",
                "操作ログ秒",
                "差（秒）",
                "目視所見",
            ]
        )
        w.writerows(rows)
