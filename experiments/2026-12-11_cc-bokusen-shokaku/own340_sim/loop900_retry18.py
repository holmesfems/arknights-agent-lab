"""Compare optional top-lane stones with the higher natural DP after 145 s.

The starting board assumes (6,0) was occupied by a cage and that the first
attempt to place stone 18 failed. The simulation uses the existing corrections
for the first fish and #29, plus measured DP after Mantra leaves the field.
"""
import argparse
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from own340_sim.ethan145 import (
    INES, MANTRA, base, dep, events, first, mid, move, pre, remove, stone, tail,
)
from own340_sim.loop_lower import FasterRecovery
from own340_sim.trag289_board import order


def active(b):
    return not b.errors and not b.leaks and not b.victory()


def branch(board, x, timing):
    def after_mantra(a):
        a.dp = 17

    actions = pre[1:2] + ([stone(timing, x, 0)] if x else [])
    s = move(board, sorted(actions, key=lambda a: a["t"]), 170.9, after_mantra)
    placed = any(e["event"] == "stone_placed" and e["manual"] and
                 157.5 < e["t"] < 170 for e in s.log)
    if x and not placed:
        return None
    slow = sorted({e["id"] for e in s.log if e["event"] == "slow" and 157.5 < e["t"] < 170.94})
    dp = [s.dp]
    if active(s):
        s = move(s, [a for a in pre if a["t"] > s.t], 186.8)
        dp.append(s.dp)
    fish = [round(s.enemies[i]["pos"][0], 2) if i in s.enemies else None for i in (60, 19)]
    if active(s):
        # Remove variance in the third Chilchuck pickup. His refund precedes Closure.
        s = move(s, first, 191, lambda b: setattr(b, "dp", 14))
        dp.append(s.dp)
    if active(s):
        t = 191.08 if s.dp >= 15 else 193.1
        changes = {193.1: t, 200.49: 200.0, 200.6: 200.1, 223.71: 223.85}
        a = [dict(e, t=changes.get(e["t"], e["t"])) for e in mid + events(218.9, 238.5)]
        s = move(s, a, 238.6)
        dp.append(s.dp)
    if active(s):
        s = move(s, tail, 249, lambda a: a.stock_sp.update(["テキサス", MANTRA]))
        dp.append(s.dp)
    if active(s):
        approach = [dict(remove(249.17), pos=[3, 0]), dep(249.2, INES, (3, 0))]
        end = [dict(e, t=311.1) if e["t"] == 312.5 else e for e in order(251.6666667)]
        s = move(s, approach + sorted(end, key=lambda a: a["t"]), 450)
    return dict(dp=dp, placed=placed, slow=slow, fish=fish, t=round(s.t, 3), k=s.kills,
                win=s.victory(), leak=s.leaks[0]["id"] if s.leaks else None,
                err=s.errors[0]["reason"] if s.errors else None)


def trial(args):
    seed, tests = args

    def prep(b):
        b.rec = FasterRecovery(b.rec.at, (seed * 219) % 800)
        b.dp = 1
        b.rng.seed(seed)

    board = move(base, pre[:1], 157.7, prep)
    assert active(board) and MANTRA not in board.units
    baseline = branch(board, 0, 0)
    rows = {"base": baseline}
    for key in tests:
        x, t = key.split("@")
        rows[key] = branch(board, int(x), float(t)) or baseline
    return dict(seed=seed, rows=rows)


def report(results):
    for key in results[0]["rows"]:
        g = [r["rows"][key] for r in results]
        print(key, len(g), sum(r["placed"] for r in g), sum(60 in r["slow"] for r in g),
              [sum(r["t"] >= t for r in g) for t in (191, 218, 238.6, 249, 290, 320)],
              sum(r["win"] for r in g), Counter(r["err"] for r in g if r["err"]),
              Counter(r["leak"] for r in g if r["leak"] is not None).most_common(4), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("label")
    cli.add_argument("seed", type=int)
    cli.add_argument("count", type=int)
    cli.add_argument("--tests", nargs="+", default=["6@157.75", "6@163.95", "4@157.75", "3@157.75"])
    cli.add_argument("--workers", type=int, default=2)
    opt = cli.parse_args()
    jobs = [(i, opt.tests) for i in range(opt.seed, opt.seed+opt.count)]
    path = Path("../../tmp/cc/codex920") / f"retry18_{opt.label}.jsonl"
    results = []
    with path.open("x", encoding="utf8") as out, Pool(opt.workers) as pool:
        for row in pool.imap(trial, jobs):
            print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
            results.append(row)
    report(results)
