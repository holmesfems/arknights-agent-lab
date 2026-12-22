"""Offline summary of IS5 trial observations. No device connection or input."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parent


def duration(seconds):
    minutes, tail = divmod(seconds, 60)
    return f"{int(minutes)}:{tail:04.1f}" if tail % 1 else f"{int(minutes)}:{int(tail):02d}"


PREVIEW_PIXELS = {
    "s": 496 * 279, "m": 608 * 342, "r": 554 * 450, "o": 286 * 450,
    "f": 800 * 450, "b": 408 * 230, "z": 336 * 189, "n": 0,
}


def check_preview(meta):
    sizes = meta["types"]
    count = sum(sizes.values())
    if count != meta["count"] or count <= 0 or meta["lost"] or sizes["n"] != meta["zero"]:
        raise ValueError("preview counts are inconsistent")
    pixels = sum(PREVIEW_PIXELS[key] * qty for key, qty in sizes.items())
    cut = round(100 * (1 - pixels / (count * PREVIEW_PIXELS["f"])), 1)
    if pixels != meta["pixels"] or cut != meta["cut"]:
        raise ValueError("preview area is inconsistent")


def read_runs(root=ROOT):
    runs = json.loads((root / "runs.json").read_text(encoding="utf-8-sig"))
    with (root / "battle.csv").open(encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))
    keys = [(row["run"], row["stage"], int(row["id"])) for row in rows]
    if len(set(keys)) != len(rows):
        raise ValueError("duplicate battle observation")
    expected = []
    seen = set()
    prior_history = None
    for run in runs:
        rid = run["id"]
        if rid in seen:
            raise ValueError(f"{rid} is repeated")
        seen.add(rid)
        if run["difficulty"] != 10 or run["result"] not in {"clear", "loss", "open"}:
            raise ValueError(f"check result or difficulty in {rid}")
        if run["result"] != "open":
            lost = int(run["result"] == "loss")
            if sum(run["combat"]) + lost != len(run["battles"]):
                raise ValueError(f"inconsistent battle count in {rid}")
        if len(run["openings"]) != len(run["battles"]):
            raise ValueError(f"missing opening in {rid}")
        if prior_history is not None and run["history"] != prior_history:
            raise ValueError(f"history does not carry over in {rid}")
        prior_history = run["history_after"]
        if "preview" in run:
            check_preview(run["preview"])
        for opening, (stage, start, stop) in zip(run["openings"], run["battles"]):
            if stop < start:
                raise ValueError(f"bad interval in {rid}")
            if opening:
                filename = root / f"{opening}.chart.json"
                chart = json.loads(filename.read_text(encoding="utf-8-sig"))
                if chart["stage"] != stage or chart["format"] != "chart/1":
                    raise ValueError(f"chart mismatch in {rid}: {opening}")
            expected.extend((rid, stage, i) for i in range(start, stop + 1))
    if keys != expected:
        raise ValueError("observation ids, order, or stages disagree with runs.json")
    return runs, rows


def report(runs, rows):
    closed = [r for r in runs if r["result"] != "open"]
    wins = [r for r in closed if r["result"] == "clear"]
    print(f"難易度10  クリア {len(wins)}/{len(closed)}  進行中 {len(runs)-len(closed)}")
    if wins:
        print("クリア時間の中央値", duration(median(r["seconds"] for r in wins)))
    print("戦闘勝利", sum(sum(r["combat"]) for r in closed), "/", sum(len(r["battles"]) for r in closed),
          "観測", len(rows), "件")
    for r in runs:
        rid = r["id"]
        observations = [v for v in rows if v["run"] == rid]
        counts = " / ".join(f"{s} {b-a+1}" for s, a, b in r["battles"])
        print(rid, r["end"], duration(r["seconds"]), f"観測 {len(observations)}", counts)
    print("判断用プレビューの画素数。全件800×450と比較")
    for r in runs:
        if "preview" in r:
            meta = r["preview"]
            print(r["id"], f'{meta["count"]}件', f'{meta["pixels"]:,}画素', f'{meta["cut"]}%減')
    print("緊急授業の戦闘区間のみ")
    for r in runs:
        for stage, start, stop in r["battles"]:
            if stage != "緊急授業":
                continue
            obs = [v for v in rows if v["run"] == r["id"] and start <= int(v["id"]) <= stop]
            hp = [int(v["life"]) for v in obs if v["life"]]
            notes = sum(bool(v["check"]) for v in obs)
            print(r["id"], f"{len(obs)}件", f"要確認 {notes}件",
                  f"最低耐久表示 {min(hp, default='?')}（観測範囲内）")


if __name__ == "__main__":
    report(*read_runs())
