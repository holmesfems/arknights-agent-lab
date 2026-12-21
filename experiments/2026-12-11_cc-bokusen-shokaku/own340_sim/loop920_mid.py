"""Offline paired trials after the existing 145 s checkpoint.

Run from the experiment folder with python -m own340_sim.loop920_mid.
The measured lane, kill #29 and DP/SP assumptions are from ethan145.
Do not use the absolute win rates as estimates for the full stage.
"""
import argparse
import json
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from own340_sim.ethan145 import (
    INES, MANTRA, base, dep, events, first, mid, move, pre, remove, stone, tail,
)
from own340_sim.trag289_board import order

OUT = Path("../../tmp/cc/codex920")


def active(b):
    return not b.errors and not b.leaks and not b.victory()


def trial(job):
    seed, first_s2, second_s2, kal_dp, trag, asc, extra, third_s2, flag = job
    e1 = [dict(a, t=first_s2) if a["t"] == 163.87 else a for a in pre]
    # The 145 s checkpoint already represents a missed stone 18.
    # Probe one further attempt on that same tile, conditional on it being free.
    original = lambda a: a.rng.seed(seed)
    placed = False
    if extra:
        s = move(base, sorted(e1 + [stone(extra, 6, 0)], key=lambda a: a["t"]), 186.8, original)
        placed = any(a["event"] == "stone_placed" and a["manual"] and
                     145 < a["t"] < 170 and tuple(a["pos"]) == (6, 0) for a in s.log)
    if not placed:
        s = move(base, e1, 186.8, original)
    before = (s.dp, s.stock)
    slowed = sorted(set(a["id"] for a in s.log if a["event"] == "slow" and 145 < a["t"] < 171))
    if active(s):
        s = move(s, first, 191, lambda a: setattr(a, "dp", kal_dp))
    if active(s):
        kal_t = 191.08 if kal_dp >= 13 else 193.1
        to_kal = [dict(a, t=kal_t) for a in mid[:2]]
        if asc <= 193.2:
            to_kal.append(dict(mid[3], t=asc))
            to_kal.sort(key=lambda a: a["t"])
        s = move(s, to_kal, 193.2)
    fish = [round(s.enemies[i]["pos"][0], 2) if i in s.enemies else None for i in (60, 19)]
    if active(s):
        e2 = [dict(a, t={223.71: 223.85, 225: second_s2}.get(a["t"], a["t"]))
              for a in events(218.9, 238.5)]
        after_kal = [a for a in mid[2:] if a["t"] != 200.6]
        if asc > 193.2:
            after_kal.append(dict(mid[3], t=asc))
        s = move(s, sorted(after_kal + e2, key=lambda a: a["t"]), 238.6)
    birds = [i for i in (42, 43, 44) if i in s.enemies] if active(s) else None
    if active(s):
        s = move(s, tail, 249, lambda a: a.stock_sp.update(["テキサス", MANTRA]))
    if active(s):
        approach = [dict(remove(249.17), pos=[3, 0]), dep(249.2, INES, (3, 0))]
        changes = {280: third_s2, 335: round(third_s2 + 55, 4), 312.5: flag}
        end = [dict(a, t=changes.get(a["t"], a["t"])) for a in order(trag)]
        s = move(s, approach + sorted(end, key=lambda a: a["t"]), 450)
    return dict(seed=seed, first=first_s2, second=second_s2, dp=kal_dp, trag=trag, asc=asc,
                extra=extra, third=third_s2, flag=flag, placed=placed, slowed=slowed, before=before,
                fish=fish, birds=birds, t=round(s.t, 3), k=s.kills, win=s.victory(),
                leak=s.leaks[0]["id"] if s.leaks else None,
                err=s.errors[0]["reason"] if s.errors else None,
                skills=[round(a["t"], 2) for a in s.log if a["event"] == "skill"
                        and a.get("name") == "イーサン" and a["t"] > 145])


def report(rows):
    keys = ("first", "second", "dp", "asc", "extra", "third", "flag")
    for key in sorted(set(tuple(r[k] for k in keys) for r in rows)):
        g = [r for r in rows if tuple(r[k] for k in keys) == key]
        print(key, len(g), [sum(r["t"] >= x for r in g) for x in (218, 238.6, 249, 264, 290, 320)],
              sum(r["win"] for r in g), sum(r["placed"] for r in g), Counter(r["err"] for r in g if r["err"]),
              Counter(r["leak"] for r in g if r["leak"] is not None).most_common(3), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("label")
    cli.add_argument("start", type=int)
    cli.add_argument("count", type=int)
    cli.add_argument("--workers", type=int, default=4)
    cli.add_argument("--first", nargs="+", type=float, default=[163.87, 164.5, 165.4, 166.5, 167.8, 169.4])
    cli.add_argument("--second", nargs="+", type=float, default=[225.0])
    cli.add_argument("--dp", nargs="+", type=int, default=[12])
    cli.add_argument("--asc", nargs="+", type=float, default=[200.6])
    cli.add_argument("--extra", nargs="+", type=float, default=[0.0])
    cli.add_argument("--third", nargs="+", type=float, default=[280.0])
    cli.add_argument("--flag", type=float, default=312.5)
    cli.add_argument("--reuse", help="Prior label for identical openings. Only run the"
                     " suffix comparison for seeds which survived to 270 seconds.")
    cli.add_argument("--trag", type=float, default=251.6666667)
    args = cli.parse_args()
    assert mid[3]["t"] == 200.6 and mid[3]["op"] == "skill"
    jobs = [(i, a, b, dp, args.trag, asc, ex, c, args.flag) for i in range(args.start, args.start + args.count)
            for a in args.first for b in args.second for dp in args.dp for asc in args.asc
            for ex in args.extra for c in args.third
            if a + 55 <= b + 0.001 and b + 55 <= c + .001]
    if args.reuse:
        with (OUT / f"mid_{args.reuse}.jsonl").open(encoding="utf8") as old:
            seen = {(r["seed"], r["first"], r["second"], r["dp"], r["trag"], r["asc"], r.get("extra", 0)): r
                    for r in map(json.loads, old)}
        assert all(job[:7] in seen and job[7] > 270 and seen[job[:7]].get("third", 280) > 270
                   for job in jobs)
        jobs = [job for job in jobs if seen[job[:7]]["t"] >= 270]
    rows = []
    start = time.monotonic()
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / f"mid_{args.label}.jsonl").open("x", encoding="utf8") as f, Pool(args.workers) as pool:
        for r in pool.imap(trial, jobs):
            print(json.dumps(r, ensure_ascii=False), file=f, flush=True)
            rows.append(r)
            if len(rows) % 200 == 0:
                print(len(rows), len(jobs), round(time.monotonic() - start, 1), flush=True)
    report(rows)
