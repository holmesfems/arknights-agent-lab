"""Check the first affordable stone after Mantra as a timing sensitivity test."""
import argparse
import json
from multiprocessing import Pool
from pathlib import Path

from own340_sim.loop920_direct import (
    BOARDS, DP, LAST, MANTRA, TRAG, TRAG_AT, alive, m, move, remove, report,
    skill, start, stone, summary,
)


def early_direct(s, dp, seed):
    def setup(a):
        a.dp = dp
        a.stock_sp.add(MANTRA)
        a.rng.seed(seed)

    cmds = [m(251.8 if dp == 20 else 249.2), skill(TRAG_AT, TRAG), skill(261.8, MANTRA)]
    cmds.sort(key=lambda a: a['t'])
    # The observed natural income ticks on these boards are at 250.4 or 251.0,
    # and then at four-second intervals. Never spend the DP reserved for Mantra.
    for t in [250.5, 251.1, 254.5, 255.1, 258.5, 259.1, 261.9, 262.5, 263.1, 266.5, 267.1]:
        if t <= max(249.2, 249.1 + (23 - dp) * 4):
            continue
        ev = [a for a in cmds if s.t < a['t'] <= t]
        s = move(s, ev, t, setup if s.t < 249.1 else None)
        if not alive(s) or (MANTRA in s.units and s.dp >= -3):
            break
    return s


def compare(job):
    board, dp, seed = job
    origin = start(board)
    a = early_direct(origin, dp, seed)
    group = {}
    for x in (0, 1, 2, 3):
        end = a
        if alive(a):
            tail = list(LAST)
            if a.t < TRAG_AT:
                tail.append(skill(TRAG_AT, TRAG))
            if a.t < 261.8:
                tail.append(skill(261.8, MANTRA))
            if x:
                tail.append(stone(round(a.t + .1, 3) if a.dp >= -3 else 271, x, 0))
            tail.append(dict(remove(300.9), pos=[3, 0]))
            end = move(a, sorted(tail, key=lambda e: e['t']), 450)
        group['direct' + (str(x) if x else '')] = summary(end)
    return dict(board=board, dp=dp, seed=seed, k=origin.kills,
                stone3=(3, 0) in origin.stones, rows=group)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('label')
    cli.add_argument('seed', type=int)
    cli.add_argument('count', type=int)
    cli.add_argument('--workers', default=3, type=int)
    args = cli.parse_args()
    jobs = [(b, DP[(i + 2*j) % len(DP)], args.seed + i)
            for i in range(args.count) for j, b in enumerate(BOARDS)]
    data = []
    out = Path('../../tmp/cc/codex920') / f'direct_{args.label}.jsonl'
    with out.open('x', encoding='utf8') as f, Pool(args.workers) as pool:
        for result in pool.imap(compare, jobs):
            print(json.dumps(result, ensure_ascii=False), file=f, flush=True)
            data.append(result)
    report(data)
