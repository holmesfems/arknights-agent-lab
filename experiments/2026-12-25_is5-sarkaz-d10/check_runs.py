"""Check this trial ledger, its frame notes and the fixed-view ammo reader offline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from runpy import run_path

import numpy as np

from lesson_ammo import changes, read_ammo
from lesson_compare import CASES

HERE = Path(__file__).resolve().parent
# 12/24 starts on R11 with two points. The next batch starts on R16 with zero.
checks = run_path(str(HERE.parent / "2026-12-24_is5-sarkaz-d10" / "check_runs.py"))
require = checks["require"]


def test_ammo():
    # BGR colours on a normal screen and a dimmed pause. No game images needed.
    frame = np.zeros((900, 1600, 3), dtype=np.uint8)
    require(read_ammo(frame) is None, "unknown view")
    frame[519:522, 1068:1096] = [224, 186, 108]
    require(read_ammo(frame) is None, "missing skill bar")
    for count in range(7):
        for i, x in enumerate(range(1069, 1166, 18)):
            frame[524:528, x:x + 9] = [55, 168, 229] if i < count else [23, 52, 83]
        for view in (frame, frame // 2):
            require(read_ammo(view) == count, f"残弾 {count}")
    frame[524:528, 1087:1096] = [23, 52, 83]
    require(read_ammo(frame) is None, "gap between lit segments")
    require(changes(enumerate([None, 0, 6, 6, 5, None, 5, 4])) == {6: 2, 5: 4, 4: 7}, "pause")
    for seq in ([6, 4], [6, 5, 6]):
        try:
            changes(enumerate(seq))
        except ValueError:
            continue
        raise ValueError(f"invalid transition {seq}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--film", type=Path, help="optional local recording root for 12/25")
    args = parser.parse_args()
    test_ammo()
    runs = json.loads((HERE / "runs.json").read_text("utf-8-sig"))
    notes = json.loads((HERE / "highlights.json").read_text("utf-8-sig"))
    checks["check_runs"](runs, notes, start_run=16, initial_balance=0)
    require([r["run"] for r in runs] == ["R16", "R17"], "試行ID")
    require(sum(r["bookmarks"] for r in runs) == 2116, "魂のしおり")
    require(len({case.clip for case in CASES}) == 5, "比較するクリップ")
    for case in CASES:
        if case.clip in {"r16f", "r17d"}:
            marks = {n for n, _ in notes[case.clip]["highlights"]}
            require(set(case.samples) <= marks, f"{case.clip} の比較場面")
    if args.film:
        root = args.film.resolve(strict=True)
        require(set(notes) == {p.parent.name for p in root.glob("*/battle.meta.json")}, "録画一覧")
        checks["check_films"](root, notes)


if __name__ == "__main__":
    main()
