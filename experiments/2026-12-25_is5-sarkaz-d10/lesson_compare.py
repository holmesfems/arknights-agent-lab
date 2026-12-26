"""Compare Wis'adel S3 on [9,4] facing left in the five annotated lesson clips.

Reads local 1600×900 Japanese recordings only. No emulator connection.
"""
from __future__ import annotations

import argparse
import base64
import csv
from dataclasses import dataclass
from html import escape
from pathlib import Path
import sys

import cv2

from lesson_ammo import changes, frames, read_ammo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from compare_runs import Movie


@dataclass(frozen=True)
class Case:
    clip: str
    dp: int
    atk: int
    panel: int
    # Inclusive interval in the original recording. Stop before redeployment.
    interval: tuple[int, int]
    # Manually selected flight / contact / aftermath / revival or remaining HP.
    # R15 is a negative control. Its first three frames are samples only.
    samples: tuple[int, int, int, int]
    remaining: int | None
    result: str
    comment: str


CASES = (
    Case("r13d", 10, 5944, 904, (913, 1338), (997, 999, 1003, 1687), 4,
         "復活", "左の影が被弾後も残る。6発を使い切る。"),
    Case("r14d", 0, 5104, 2065, (2074, 2697), (2122, 2126, 2132, 3007), 5,
         "復活", "イネスを先に配置した別編成。左の影が消える。"),
    Case("r15d", 1, 6644, 1141, (1152, 1592), (1212, 1256, 1546, 1824), None,
         "約85%残る", "着弾を確認できず。比較用に残弾5・4・1発の場面を並べた。"),
    Case("r16f", 20, 4544, 768, (781, 1384), (1098, 1100, 1104, 1567), 3,
         "約2割残る", "左の影が消えた直後に4発目。復活は下段での次のS3。"),
    Case("r17d", 0, 5226, 1087, (1100, 1497), (1146, 1148, 1156, 2083), 5,
         "復活", "影は残る。2発を残した状態でクレーンで回収。"),
)


def scan(movie, case):
    lo, hi = case.interval
    cap = movie.cap
    if not movie.times:
        raise ValueError(f"{case.clip} の時刻表を確認してください")
    shots = {}
    images = {}
    for n, frame, count in frames(cap, lo, hi):
        shots[n] = count
        if n in case.samples:
            images[n] = crop(frame)
    contact = shots[case.samples[1]]
    steps = changes(shots.items())
    expected = 2 if case.clip == "r17d" else 0
    if expected not in steps or min(steps) != expected:
        raise ValueError(f"{case.clip} 残弾の遷移が不完全 {steps}")
    if case.remaining is not None and contact != case.remaining:
        raise ValueError(f"{case.clip} 着弾付近の残弾が目視と不一致 {contact}")
    for n in sorted(set(case.samples + tuple(steps.values())) - images.keys()):
        if n >= movie.count or not cap.set(cv2.CAP_PROP_POS_FRAMES, n):
            raise ValueError(f"{case.clip} F{n} 範囲外")
        ok, frame = cap.read()
        if not ok or (n in steps.values() and read_ammo(frame) != shots[n]):
            raise ValueError(f"{case.clip} F{n} 再読込失敗")
        images[n] = crop(frame)
    return steps, images


def crop(frame):
    ok, jpg = cv2.imencode(".jpg", frame[222:558, 661:1201], [cv2.IMWRITE_JPEG_QUALITY, 93])
    if not ok:
        raise ValueError("画像の変換に失敗")
    return base64.b64encode(jpg).decode("ascii")


def article(case, steps, images):
    number = case.clip[:3].upper()
    badge = "着弾未確認" if case.remaining is None else f"着弾付近で残り{case.remaining}発"
    labels = ("対照・残り5発", "対照・残り4発", "対照・残り1発") if case.remaining is None else (
        "影へ向かう弾", "着弾付近", "被弾後の影の位置")
    result = escape(case.result)
    parts = [f'<article><header><h2>{number}</h2><b>{badge}</b><strong>{result}</strong></header>',
             f'<p>初期観測 DP {case.dp}　S3直前 ATK {case.atk}（F{case.panel}）　{escape(case.comment)}</p>',
             '<div class="frames">']

    def picture(n, label, group):
        caption = f"{label}　F{n}"
        return (f'<figure data-group="{group}"><button aria-label="{number} {caption}を拡大">'
                f'<img alt="{number} {caption}" src="data:image/jpeg;base64,{images[n]}"></button>'
                f'<figcaption>{caption}</figcaption></figure>')

    for n, label in zip(case.samples, (*labels, result)):
        parts.append(picture(n, label, "event"))
    for count, n in steps.items():
        parts.append(picture(n, f"残り{count}発", count))
    parts.append('</div></article>')
    return "".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path, help="12/24 の film フォルダー")
    parser.add_argument("current", type=Path, help="12/25 の film フォルダー")
    parser.add_argument("--out", required=True, type=Path, help="ローカルの比較結果用ディレクトリ")
    args = parser.parse_args()
    cards = []
    rows = []
    for case in CASES:
        base = args.previous if case.clip in {"r13d", "r14d", "r15d"} else args.current
        movie = Movie(base / case.clip / "battle.mp4")
        try:
            steps, images = scan(movie, case)
            cards.append(article(case, steps, images))
            for count, n in steps.items():
                rows.append((case.clip, count, n, movie.time(n)))
            print(case.clip, steps)
        finally:
            movie.cap.release()
    args.out.mkdir(parents=True, exist_ok=True)
    template = Path(__file__).with_suffix(".html").read_text("utf-8")
    (args.out / "index.html").write_text(template.replace("<!--CASES-->", "\n".join(cards)), encoding="utf-8")
    with (args.out / "ammo.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("clip", "ammo", "frame", "recording_elapsed_sec"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
