"""Compare Saileach S3 and Ines timings after the 301 s deployment.

Use the same corrected boards and SP assumptions as early289. Up to 308 s
the events and RNG are shared by every timing within a board and seed.
The rush comparison forks at 302 s and adds the stored SP bonus to match
the S3 READY indicator seen in own51064 before 304 s.
The delayed comparison reproduces own52010's DP 15 at 303.7 s and compares
casts from a shared 307.5 s board, including an earlier Ines swap.
"""
import argparse
import json
from collections import Counter
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

from own340_sim.trag289_board import INES, SAIL, make, move, order

PLAN = order(251.6666667)
CASES = [(312.5, 321), (311.1, 321), (310, 320.1), (311.5, 322.25),
         (312.5, 322.5), (313.9, 323.25)]
REFINE = [(t, 321) for t in (312.5, 310.85, 311.1, 311.35, 311.7, 312.0)]
RUSH = [(t, 321) for t in (311.1, 303.1, 304.1, 305.5, 307.5, 309.1)]
DELAYED = [(t, 321) for t in (311.1, 307.9, 308.4, 308.9, 309.4, 310.0, 310.6)]
DELAYED += [(308.4, 318.5), (308.9, 319.0), (309.4, 319.5)]


@lru_cache(None)
def checkpoint(board):
    s = make(board, 251.5)
    assert s.t == 251.5 and not s.errors and not s.leaks
    return s


def branch(s, flag, ines):
    edits = {312.5: flag, 320.8: round(ines - .2, 3), 321: ines}
    events = [dict(a, t=edits.get(a["t"], a["t"])) for a in PLAN if a["t"] > s.t]
    end = move(s, sorted(events, key=lambda a: a["t"]), 450)
    skills = {a["name"]: a["t"] for a in end.log if a["t"] >= s.t and a["event"] == "skill"
              and a.get("name") in (SAIL, INES)}
    throws = [a for a in end.log if a["t"] >= s.t and a["event"] == "flag_throw"]
    return dict(flag=flag, ines=ines, t=round(end.t, 2), k=end.kills, win=end.victory(),
                leak=end.leaks[0]["id"] if end.leaks else None,
                err=end.errors[0]["reason"] if end.errors else None,
                target=throws[0]["pos"] if throws else None,
                sail_t=skills.get(SAIL), ines_t=skills.get(INES))


def trial(job):
    board, seed, cases = job
    rush = cases == RUSH
    delayed = cases == DELAYED
    fork = 307.5 if delayed else 302 if rush else 308

    def prepare(a):
        a.rng.seed(seed)
        if rush or delayed:
            a.stock_sp.add(SAIL)

    if delayed:
        s = move(checkpoint(board), [e for e in PLAN if e["t"] < 301], 303 + 2/3, prepare)
        if not s.errors and not s.leaks and not s.victory():
            deploy = next(e for e in PLAN if e["t"] == 301)
            s = move(s, [dict(deploy, t=303.7)], fork, lambda a: setattr(a, "dp", 15))
    else:
        s = move(checkpoint(board), [e for e in PLAN if e["t"] <= fork], fork, prepare)
    ok = not s.errors and not s.leaks and s.t == fork and SAIL in s.units
    lead = sorted((round(e["pos"][1], 2), i, round(e["hp"]))
                  for i, e in s.enemies.items() if abs(e["pos"][0] - 4) < .5)
    return dict(board=board, seed=seed, t=s.t, dp=s.dp, k=s.kills,
                lead=lead[:2], sp=s.units[SAIL]["sp"] if ok else None,
                rows=[branch(s, *key) for key in cases] if ok else [])


def report(outputs, cases):
    for key in cases:
        trials = [r for a in outputs for r in a["rows"] if (r["flag"], r["ines"]) == key]
        print(key, len(trials), [sum(r["t"] >= t for r in trials) for t in (326, 335, 342)],
              sum(r["win"] for r in trials), Counter(r["err"] for r in trials if r["err"]),
              Counter(r["leak"] for r in trials if r["leak"]).most_common(3), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("label")
    parser.add_argument("start", type=int)
    parser.add_argument("count", type=int)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--boards", nargs="+", type=int, default=[30178, 30202])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--refine", action="store_true")
    mode.add_argument("--rush", action="store_true")
    mode.add_argument("--delayed", action="store_true")
    args = parser.parse_args()
    out = Path("../../tmp/cc/codex920")
    out.mkdir(exist_ok=True, parents=True)
    data = []
    cases = DELAYED if args.delayed else RUSH if args.rush else REFINE if args.refine else CASES
    jobs = [(b, seed, cases) for seed in range(args.start, args.start + args.count)
            for b in args.boards]
    with (out / f"late_{args.label}.jsonl").open("x", encoding="utf8") as f, Pool(args.workers) as p:
        for row in p.imap(trial, jobs):
            print(json.dumps(row, ensure_ascii=False), file=f, flush=True)
            data.append(row)
    report(data, cases)
