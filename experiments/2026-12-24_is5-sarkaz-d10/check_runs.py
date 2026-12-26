"""Check the run ledger and optionally the original recordings. No device access."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def check_runs(runs, notes, *, start_run=11, initial_balance=2):
    balance, previous, total, wins, observations = initial_balance, 0, 0, 0, 0
    for i, run in enumerate(runs, start_run):
        label = f"R{i}"
        first, last = run["range"]
        require(label == run["run"] and previous < first <= last, label)
        previous = last
        balance += run["ideas"] - run["spent"]
        require(balance == run["balance"] and balance >= 0, f"{label} 歴史再編")
        require(bool(run["rebuild"]) == bool(run["spent"]), f"{label} 解放")
        require(all(first <= n <= last for n in run["source"]), f"{label} リザルト")
        require(all(first <= n <= last and hp > 0 and name for n, hp, name in run["wishes"]), f"{label} 願い")
        start = first
        for stage, left, right, ok in run["battles"]:
            require(start <= left <= right <= last and stage, f"{label} {stage}")
            start = right + 1
            observations += start - left
            total += 1
            wins += int(ok)
        require((run["result"] == "未来への憧憬") == (run["battles"][-1][0] == "緊急授業" and all(b[3] for b in run["battles"])), label)
    for key, item in notes.items():
        require(key[:-1].upper() in {r["run"] for r in runs}, key)
        frames = [f for f, _ in item.get("highlights", [])]
        require(frames == sorted(set(frames)), key)
    print(f"{len(runs)}周  戦闘 {wins}/{total}  観測 {observations}  思案残高 {balance}")


def check_films(root, notes):
    import sys
    sys.path.insert(0, str(HERE.parents[1] / "scripts"))
    from recording_review import Movie, read_clip

    frames = dropped = marks = highlights = 0
    for name, entry in notes.items():
        folder = root / name
        clip = read_clip(folder, root, notes, convert=False)
        require(all(a <= b for a, b in zip(clip["times"], clip["times"][1:])), name)
        movie = Movie(folder / "battle.mp4")
        try:
            for n, _ in entry.get("highlights", []):
                require(movie.frame(n), f"{name} F{n}")
                highlights += 1
        finally:
            movie.cap.release()
        frames += clip["frames"]
        dropped += clip["dropped"]
        marks += len(clip["events"])
    print(f"{len(notes)}本  録画 {frames}  破棄 {dropped}  目印 {marks}（見どころ {highlights} を含む）")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--film", type=Path, help="optional local recording root")
    args = parser.parse_args()
    ledger = json.loads((HERE / "runs.json").read_text(encoding="utf-8-sig"))
    bookmarks = json.loads((HERE / "highlights.json").read_text(encoding="utf-8-sig"))
    check_runs(ledger, bookmarks)
    if args.film:
        check_films(args.film.resolve(), bookmarks)
