"""Freeze before the first real input. The archive separates portable and private evidence."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from combat import as_action
from extract import load, write, HERE, require
from field import Field
from replay import verify
from study import signature


def digest(path):
    data = path.read_bytes()
    if path.suffix in (".py", ".json", ".jsonl", ".md"):
        data = data.replace(b"\r\n", b"\n")
    return sha256(data).hexdigest()


def inventory(paths, base):
    return {p.relative_to(base).as_posix(): digest(p) for p in sorted(paths)}


def classify(row):
    r = row["results"]["base"]
    return (r["win"], r["win"] and not r["loss"],
            all(v["win"] and not v["loss"] for v in row["results"].values()))


def aggregate(source):
    settings, summary = load(source/"settings.json"), load(source/"summary.json")
    arms, unique, distinct_wins = {}, {}, set()
    traces = {}
    for run in summary["rows"]:
        name, seed = run["method"], run["seed"]
        rows = [json.loads(line) for line in (source/f"{name}-{seed}.jsonl").read_text(encoding="utf-8").splitlines()]
        require(len(rows) == len({r["plan"] for r in rows}) == run["proposals"], "duplicate or missing plans")
        require(run["simulations"] == len(rows)*len(settings["variants"]), "wrong simulation count")
        require(max(rows, key=lambda r:r["rank"]) == run["best"], "best not recoverable from log")
        for i, row in enumerate(rows, 1):
            require(i == row["i"] and signature(tuple(map(as_action, row["actions"]))) == row["plan"],
                    "proposal differs from saved actions")
            require(list(row["results"]) == settings["variants"], "variant mismatch")
            status = classify(row)
            require(unique.setdefault(row["plan"], status) == status, "inconsistent repetition")
            if status[0]:
                distinct_wins.add(row["plan"])
        for j, k in enumerate(("wins", "clean", "stable")):
            require(sum(classify(r)[j] for r in rows) == run[k], "count mismatch")
        arms.setdefault(name, []).append((run, rows))
        traces[name, seed] = rows
    stats = {}
    for method, group in arms.items():
        distinct = {r["plan"]:classify(r) for run, rows in group for r in rows}
        runs = [run for run, _ in group]
        stats[method] = dict(
            unique=len(distinct), unique_win=sum(a for a, _, _ in distinct.values()),
            unique_clean=sum(b for _, b, _ in distinct.values()),
            unique_stable=sum(c for _, _, c in distinct.values()),
            simulations=sum(r["simulations"] for r in runs), seconds=round(sum(r["seconds"] for r in runs), 4),
            median_best_ops=median(len(r["best"]["actions"]) for r in runs),
            non_greedy_first_wins=[next((r["i"] for r in rows if r["op"] != "greedy" and classify(r)[0]), None)
                                   for _, rows in group])
    winner = load(source/"winner.json")
    trace = traces[winner["method"], winner["seed"]]
    line = []
    i = winner["best"]["i"]
    while i is not None:
        r = trace[i-1]
        line.append({k:r[k] for k in ("i", "parent", "op", "actions", "rank", "first_issue", "plan")})
        i = r["parent"]
    return dict(settings=settings, wall_s=summary["seconds"], unique=len(unique),
                unique_win=len(distinct_wins), stats=stats, rows=summary["rows"]), line[::-1]


def freeze(source, out):
    dest = out/"manifest.json"
    if dest.exists():
        raise FileExistsError(dest)
    stats, line = aggregate(source)
    require(load(source/"winner.json") == load(out/"winner.json"), "wrong winner")
    verify(Field(), out/"best.chart.json", load(out/"winner.json")["best"])
    write(out/"comparison.json", stats)
    write(out/"lineage.json", line)
    files = [*out.glob("*.json"), *HERE.glob("*.py"), *HERE.glob("*.json")]
    files.extend([HERE.parents[1]/"scripts"/x for x in ("chart.py", "chart_ops.py", "chart_sim.py")])
    write(dest, dict(utc=datetime.now(timezone.utc).isoformat(), hash="sha256 text LF",
                     phase="before first unpause and first operator", plan=line[-1]["plan"],
                     tracked=inventory(files, HERE.parents[1]), local_study=inventory(source.iterdir(), source)))
    print(stats["stats"], "all", stats["unique"], stats["unique_win"])


def check(out, source=None):
    data = load(out/"manifest.json")
    for key, base in (("tracked", HERE.parents[1]), ("local_study", source)):
        if base is None:
            continue
        for path, checksum in data[key].items():
            require(digest(base/path) == checksum, "drift in "+path)
        print(key, len(data[key]), "ok")
    return data["plan"]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--study", type=Path)
    p.add_argument("--out", type=Path, default=HERE/"first")
    p.add_argument("--freeze", action="store_true")
    a = p.parse_args()
    if a.freeze:
        if not a.study:
            p.error("use --study PATH with --freeze")
        freeze(a.study, a.out)
    print(check(a.out, a.study))
