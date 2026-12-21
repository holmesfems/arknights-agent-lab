"""Paired, offline tests of skipping the 249 s Ines deployment.

Use the actual distribution of starting DP from own49..own52010. Compare the
same enemy board, DP and seed. Keep the rest of the late plan fixed. The
simulated post-238 stone can persist at (3,0) or (4,0), so record that too.
"""
import argparse
import json
from collections import Counter
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

from own340_sim.trag289_board import (
    INES, MANTRA, SAIL, TRAG, dep, m, make, move, order, remove, ret, skill, stone,
)

BOARDS = [30202, 30055, 30178, 30003, 30047, 30020]
DP = [20, 21, 22, 23, 21, 22, 20, 21, 22, 20, 21, 22]
TRAG_AT = 251.6666667
LAST = [dict(e, t=311.1) if e['t'] == 312.5 else e
        for e in order(TRAG_AT) if e['t'] > 261.8]


@lru_cache(None)
def start(board):
    # This checkpoint is before the first optional Ines action in make().
    s = make(board, 249.0333333)
    assert not s.leaks and not s.errors and s.t == 249.0333333
    assert s.price(MANTRA) == 28 and INES not in s.units and MANTRA not in s.units
    return s


def alive(s):
    return not (s.leaks or s.errors or s.victory())


def opening(s, dp, seed, route):
    def prepare(z):
        z.dp = dp
        z.stock_sp.add(MANTRA)
        z.rng.seed(seed)

    t = skill(TRAG_AT, TRAG)
    clear = dict(remove(249.17), pos=[3, 0])
    if route == 'ines':
        a = move(s, [clear, dep(249.2, INES, (3, 0)), t], 255.5, prepare)
        # Wait for at least 14 before collecting the nine DP retreat refund.
        while alive(a) and a.dp < 14 and a.t < 258.5:
            a = move(a, [], round(a.t + .1, 3))
        if not alive(a) or a.dp < 14 or INES not in a.units:
            return a
        ev = [ret(round(a.t + 1/30, 7), INES), m(round(a.t + .1, 3))]
    else:
        # The simulator retries deployment on each tick for 8 s. At DP20,
        # allow the natural tick after 257.2 to be used even if S3 is late.
        a = s
        ev = [m(251.8 if dp == 20 else 249.2), t]
        if route == 'clear':
            ev.append(clear)
    ev.append(skill(261.8, MANTRA))
    return move(a, sorted(ev, key=lambda e: e['t']), 266.9, prepare if a is s else None)


def finish(s, x=0):
    if not alive(s) or s.t < 266.9:
        return s
    tail = list(LAST)
    if x:
        # First check after Mantra S3. At -4 or -5, wait for another DP tick.
        tail.append(stone(267 if s.dp >= -3 else 271, x, 0))
    # A surviving stone may need to be retrieved before the Saileach swap.
    tail.append(dict(remove(300.9), pos=[3, 0]))
    return move(s, sorted(tail, key=lambda e: e['t']), 450)


def summary(s):
    log = [a for a in s.log if a['t'] > 249.04]

    def when(event, name):
        return next((round(a['t'], 3) for a in log
                     if a['event'] == event and a.get('name') == name), None)

    attempts = [a for a in log if a['event'] == 'try10']
    return dict(t=round(s.t, 2), win=s.victory(), kills=s.kills,
                error=s.errors[0]['reason'] if s.errors else None,
                leak=s.leaks[0]['id'] if s.leaks else None,
                mantra=when('deploy', MANTRA), s3=when('skill', MANTRA),
                sail=when('deploy', SAIL), flag=when('skill', SAIL),
                placed=any(not a['why'] for a in attempts),
                stone=attempts[0]['why'] if attempts else None,
                stone_t=attempts[0]['t'] if attempts else None,
                stone_dp=attempts[0]['dp'] if attempts else None)


def compare_from(origin, board, dp, seed, controls):
    group = {}
    for k in ['ines', 'direct', 'clear']:
        if k == 'clear' and (3, 0) not in origin.stones:
            group['replace3'] = group['direct3']
            continue
        a = opening(origin, dp, seed, k)
        if k == 'clear':
            group['replace3'] = summary(finish(a, 3))
            continue
        group[k] = summary(finish(a))
        if k == 'direct' or controls:
            for x in (1, 2, 3):
                group[k + str(x)] = summary(finish(a, x))
    return dict(board=board, dp=dp, seed=seed, k=origin.kills, initial=origin.dp,
                stone3=(3, 0) in origin.stones, rows=group)


def compare(job):
    return compare_from(start(job[0]), *job)


def mid_start(board):
    """Return the state immediately after Texas, before the Ines decision."""
    from own340_sim.ethan145 import base, events, first, mid, pre, tail
    a = move(base, pre, 186.8, lambda s: s.rng.seed(board))
    a = move(a, first, 191, lambda s: setattr(s, 'dp', 12))
    a = move(a, mid[:2], 193.2)
    e = [dict(k, t=223.85) if k['t'] == 223.71 else k for k in events(218.9, 238.5)]
    a = move(a, mid[2:] + e, 238.6)
    a = move(a, tail, 249, lambda s: s.stock_sp.update(['テキサス', MANTRA]))
    assert alive(a) and a.t == 249 and a.price(MANTRA) == 28
    return a


def mid_comparison(job):
    """Independent boards, selected on survival to 249 s, never on the finish."""
    board, offset, seed, controls, count = job
    a = mid_start(board)
    return [compare_from(a, board, DP[(offset + 5*i) % len(DP)], seed + i, controls)
            for i in range(count)]


def report(data):
    if not data:
        return
    print('paired', len(data), 'stone3', sum(x['stone3'] for x in data), flush=True)
    for k in data[0]['rows']:
        a = [r['rows'][k] for r in data]
        print(k, sum(x['placed'] for x in a), sum((x['s3'] or 999) <= 261.9 for x in a),
              [sum(x['t'] >= t for x in a) for t in (290, 301, 321, 342)],
              sum(x['win'] for x in a), Counter(x['error'] for x in a if x['error']),
              Counter(x['leak'] for x in a if x['leak']).most_common(3), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('label')
    parser.add_argument('seed', type=int)
    parser.add_argument('count', type=int, help='seeds per board, ideally a multiple of 12')
    parser.add_argument('--workers', default=4, type=int)
    parser.add_argument('--boards', nargs='+', type=int, default=BOARDS)
    parser.add_argument('--controls', action='store_true', help='also add stones after Ines')
    parser.add_argument('--mid', type=Path, help='mid_firstcheck output for independent 249 s boards')
    args = parser.parse_args()
    jobs = [(b, DP[(i + 2*j) % len(DP)], args.seed + i, args.controls)
            for i in range(args.count) for j, b in enumerate(args.boards)]
    if args.mid:
        selected = [r['seed'] for r in map(json.loads, args.mid.read_text(encoding='utf8').splitlines())
                    if r['first'] == 163.87 and r['t'] > 249.05 and r['dp'] == 12
                    and r['second'] == 225 and r['asc'] == 200.6 and not r['extra']]
        jobs = [(b, j, args.seed + j * args.count, args.controls, args.count)
                for j, b in enumerate(selected)]
    results = []
    path = Path('../../tmp/cc/codex920') / f'direct_{args.label}.jsonl'
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf8') as f, Pool(args.workers) as pool:
        for result in pool.imap(mid_comparison if args.mid else compare, jobs):
            for item in result if args.mid else [result]:
                print(json.dumps(item, ensure_ascii=False), file=f, flush=True)
                results.append(item)
    report(results)
