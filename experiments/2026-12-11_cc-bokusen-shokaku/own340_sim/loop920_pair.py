"""Compare (1,0)+(2,0) with (1,0)+(3,0) in the low-DP two-stone route.

Use an identical observed meter at 275.42 in each pair. A blocked second
choice falls back to (3,0) at the same paused time. The two income scenarios
are separate; Saileach placement times come from own59008 and own60001.
"""
import argparse
from collections import Counter
import json
from multiprocessing import Pool
from pathlib import Path

from own340_sim.loop920_swap import (
    BOARDS, FLAGS, LAST, Recovery, alive, at_swap, before_second, branch, move, stone,
)


def place(s, x):
    def reset(d):
        d.dp = 1
        d.rec = Recovery(d.rec.at, 210)

    a = move(s, [stone(275.4333333, x, 0)] +
             [dict(e, t=291.5666667) if e["t"] == 291.5 else e
              for e in LAST if 275.4 < e["t"] < 301], 306.7, reset)
    why = next(e["why"] for e in a.log if e["event"] == "try10" and e["t"] > 275.4)
    cases = {}
    for deploy, flag in FLAGS:
        b = at_swap(a, deploy, flag) if alive(a) else None
        cases[str(round(flag, 2))] = branch(b, 321.) if b else None
    return dict(why=why, t=round(a.t, 2), result=cases,
                slow=[(round(e["t"], 2), e["pos"]) for e in a.log
                      if e["event"] == "slow" and e["id"] == 55 and e["t"] > 269])


def trial(args):
    board, seed, first = args
    a = before_second(board, seed, 20 + seed % 4, first)
    if a is None:
        return
    return dict(board=board, seed=seed, first=round(first, 2), k=a.kills,
                x3=place(a, 3), x2=place(a, 2))


def report(rows):
    for first in sorted({r["first"] for r in rows}):
        group = [r for r in rows if r["first"] == first]
        print("First", first, "pairs", len(group),
              "x2", Counter(r["x2"]["why"] for r in group),
              "x3", Counter(r["x3"]["why"] for r in group))
        for _, flag in FLAGS:
            k = str(round(flag, 2))
            a = [r["x3"]["result"][k] for r in group]
            b = [(r["x3"] if r["x2"]["why"] else r["x2"])["result"][k] for r in group]
            def metrics(results):
                available = [v for v in results if v]
                return [len(available), sum(v["t"] >= 335 for v in available),
                        sum(v["win"] for v in available),
                        sum(v["leak"] == 55 for v in available)]
            delta = Counter(int(bool(y and y["win"])) - int(bool(x and x["win"]))
                            for x,y in zip(a,b))
            print(k, "320/335/won/out55", metrics(a), metrics(b),
                  "+", delta[1], "-", delta[-1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("seed", type=int)
    parser.add_argument("count", type=int)
    parser.add_argument("--workers", type=int, default=2)
    opt = parser.parse_args()
    jobs = [(b, opt.seed + j*opt.count + i, first)
            for b,j in zip(BOARDS, range(len(BOARDS))) for i in range(opt.count)
            for first in (268.9666667, 269.9666667, 270.9333333)]
    rows = []
    out = Path("../../tmp/cc/codex920") / f"pair920_{opt.seed}.jsonl"
    with out.open("x", encoding="utf8") as fp, Pool(opt.workers) as pool:
        for r in pool.imap(trial, jobs):
            if not r:
                continue
            rows.append(r)
            print(json.dumps(r, ensure_ascii=False), file=fp, flush=True)
    report(rows)
