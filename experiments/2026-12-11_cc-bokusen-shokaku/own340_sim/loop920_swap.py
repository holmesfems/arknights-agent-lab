"""Paired timing sensitivity after the two late stones in own60001 (920).

Use the measured two Saileach placements and their S3 times. Within each
placement all variants start at the same 320 s checkpoint. Bind and kill
sequences remain simulated. Stage early positions are approximate.
"""
from collections import Counter
from multiprocessing import Pool
import argparse
import json
from pathlib import Path

from seven_sim import Recovery
from own340_sim.loop920_stones import BOARDS, SAIL, LAST, alive, move, start, opening, stone
from own340_sim.loop920_direct import INES

# 320.833 retreat and 321.000 Ines are the live control.
SWAPS = (320.6, 321., 321.4, 321.5666667, 322.0333333, 322.5, 323.)
FLAGS = ((306.8, 310.8333333), (310.8333333, 311.8666667))


def before_second(board, seed, dp, first=269.9666667):
    s = opening(start(board), dp, seed, 'ines')
    if not alive(s):
        return
    cut = max(268.9333333, round((round(first * 30) - 2) / 30, 7))
    a = move(s, [e for e in LAST if s.t < e["t"] < first], cut)
    if not alive(a):
        return
    a = move(a, [stone(first, 1, 0)], 275.4, lambda x: setattr(x, "dp", -3))
    if alive(a) and any(e["event"] == "try10" and not e["why"] and
                        e["t"] > 268.94 for e in a.log):
        return a


def two_stones(board, seed, dp):
    a = before_second(board, seed, dp)
    if a is None:
        return

    def set_meter(x):
        x.dp = 1
        x.rec = Recovery(x.rec.at, 210)  # 40 px of 150 at 275.42 s

    b = move(a, [stone(275.4333333, 3, 0)] +
             [dict(e, t=291.5666667) if e["t"] == 291.5 else e
              for e in LAST if 275.4 < e["t"] < 301], 306.7, set_meter)
    if alive(b) and all(not e["why"] for e in b.log if e["event"] == "try10"
                        and e["t"] >= 269.94):
        return b


def at_swap(b, deploy, flag):
    if deploy > 310:
        b = move(b, [], 310.7666667)
        if not alive(b):
            return

    def prep(s):
        s.stock_sp.add(SAIL)
        s.dp = 17

    actions = [dict(e, t=deploy if e["t"] == 301 else flag)
               for e in LAST if 301 <= e["t"] <= 311.1]
    a = move(b, actions, 320., prep)
    if alive(a) and SAIL in a.units:
        return a


def branch(a, t):
    times = {320.8: round(t - 1/6, 7), 321: t, 323.9: 324.}
    actions = [dict(e, t=times.get(e["t"], e["t"])) for e in LAST if e["t"] > 320]
    # For the three later swaps Tragodia S3 precedes the changeover.
    s = move(a, sorted(actions, key=lambda x: x["t"]), 450)
    return dict(ines=round(t, 3), t=round(s.t, 3), kills=s.kills, win=s.victory(),
                leak=s.leaks[0]["id"] if s.leaks else None,
                error=s.errors[0]["reason"] if s.errors else None,
                placed=next((e["t"] for e in s.log if e["t"] > 320 and
                             e["event"] == "deploy" and e.get("name") == INES), None))


def trial(job):
    board, i, count, seed0, flags = job
    data = []
    for j in range(count):
        seed = seed0 + count * i + j
        s = two_stones(board, seed, (20, 21, 22, 23)[(j+i) % 4])
        if s is None:
            continue
        for deploy, flag in flags:
            a = at_swap(s, deploy, flag)
            if a is None:
                continue
            heads = sorted((round(e["remaining"], 2), k) for k, e in a.enemies.items()
                           if e["pos"][1] < .5 and 3.5 <= e["pos"][0] <= 6)
            data.append(dict(board=board, seed=seed, flag=round(flag, 3), k=a.kills,
                             head=heads[:2], rows=[branch(a, t) for t in SWAPS]))
    return data


def report(rows):
    for flag in sorted({v["flag"] for v in rows}):
        boards = [r for r in rows if r["flag"] == flag]
        print("flag", flag, "n", len(boards), "kills", Counter(b["k"] for b in boards))
        for j, key in enumerate(SWAPS):
            results = [b["rows"][j] for b in boards]
            delta = Counter(int(r["win"]) - int(b["rows"][1]["win"])
                            for r,b in zip(results, boards))
            print(round(key, 3), [sum(x["t"] >= t for x in results) for t in (327.2, 335, 342)],
                  "win", sum(x["win"] for x in results), "+", delta[1], "-", delta[-1],
                  "errors", Counter(x["error"] for x in results if x["error"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("seed", type=int)
    parser.add_argument("count", type=int)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--late-only", action="store_true")
    args = parser.parse_args()
    flags = FLAGS[-1:] if args.late_only else FLAGS
    jobs = [(b, i, args.count, args.seed, flags) for i,b in enumerate(BOARDS)]
    rows = []
    dest = Path("../../tmp/cc/codex920") / f"swap920_{args.seed}.jsonl"
    with dest.open("x", encoding="utf8") as out, Pool(args.workers) as pool:
        for group in pool.imap_unordered(trial, jobs):
            for v in group:
                print(json.dumps(v, ensure_ascii=False), file=out, flush=True)
            rows.extend(group)
    report(rows)
