"""Offline 920 comparison for the early (-3 DP) stone in own59008.

The natural approach of enemy 55 is later than in this film. Also try
starting nearer the turn to model the faster approach. The approach
offset is a sensitivity test. Do not infer frequencies from these cases.
"""
from collections import Counter
from pathlib import Path
import argparse
import json

from seven_sim import Recovery
from own340_sim.loop920_stones import BOARDS, LAST, SAIL, alive, finish, move, opening, start, stone

# Test plans for the (3,0), (2,0) inputs on the earliest first placement.
# Never delay Ethan. A second attempt on a short cooldown cannot spend DP.
VARIANTS = {
    'normal': (275.4333333, 280.0333333),
    'earlier2': (273.2666667, 280.0333333),
    'earlier23': (273.2666667, 277.5, 280.0333333),
    'middle23': (274.2333333, 278.5, 280.0333333),
}


def first_stone(s, y):
    def prep(a):
        a.dp = -3
        a.stock_sp.add(SAIL)
        e = a.enemies[55]
        if y is None:
            return
        x, old_y = e['pos']
        assert x == 0 and e['_path'][-1][1] == (0, 0)
        e['pos'] = e['range_key'] = (0., y)
        e['remaining'] += y - old_y
        e['touch'] = {(0, 0)}

    return move(s, [stone(268.9666667, 1, 0)], 271.1666667, prep)


def result(s, times, next_tick):
    def adjust(a):
        # -3 - 2 + 5 = 0. Re-anchor natural recovery at the observed tick.
        a.dp = 0
        a.rec = Recovery(a.rec.at, 800 - 2 * (round(next_tick * 100) - 27117))

    events = [stone(t, 3 if not i else 2, 0) for i, t in enumerate(times)]
    events.extend(dict(e, t=291.5666667) if e['t'] == 291.5 else e for e in LAST
                  if 271.17 < e['t'] < 301)
    d = move(s, sorted(events, key=lambda e: e['t']), 301.1, adjust)
    a = finish(d) if alive(d) and d.t >= 301 else d
    log = [e for e in a.log if e['t'] > 268.94]
    return dict(k=a.kills, t=round(a.t, 2), won=a.victory(),
                dp301=d.dp if d.t >= 301 else None,
                leak=a.leaks[0]['id'] if a.leaks else None,
                error=a.errors[0]['reason'] if a.errors else None,
                tried=[(round(e['t'], 2), e['pos'][0], e['why'])
                       for e in log if e['event'] == 'try10'],
                slows=[(round(e['t'], 2), e['pos'], e['manual'])
                       for e in log if e['event'] == 'slow' and e['id'] == 55],
                flag=next((round(e['t'], 2) for e in log
                           if e['event'] == 'skill' and e['name'] == SAIL), None))


def cases(n, first_seed):
    for j, board in enumerate(BOARDS):
        for i in range(n):
            seed = first_seed + n * j + i
            s = opening(start(board), (21, 22, 23)[(i+j) % 3], seed, 'ines')
            if not alive(s):
                continue
            s = move(s, [e for e in LAST if s.t < e['t'] < 268.93], 268.9333333)
            if not alive(s) or 55 not in s.enemies:
                continue
            e = s.enemies[55]
            if e['pos'][0] != 0 or not e['_path'] or e['_path'][-1][1] != (0, 0):
                continue
            y0 = round(e['pos'][1], 3)
            for y in (None, .03):
                f = first_stone(s, y)
                if not alive(f):
                    continue
                tick = (272.2, 273.37, 271.79)[i % 3]
                data = {k: result(f, v, tick) for k, v in VARIANTS.items()}
                yield dict(board=board, seed=seed, y0=y0, y=y, tick=tick, rows=data)


def report(rows):
    for y in (None, .03):
        for key in VARIANTS:
            a = [r['rows'][key] for r in rows if r['y'] == y]
            print('y', y, key, len(a), '3 stones',
                  sum(sum(not t[2] for t in w['tried']) == 3 for w in a),
                  'at 301,321,342', [sum(w['t'] >= t for w in a) for t in (301, 321, 342)],
                  'wins', sum(w['won'] for w in a),
                  'errors', Counter(w['error'] for w in a if w['error']))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('seed', type=int)
    ap.add_argument('count', type=int)
    args = ap.parse_args()
    data = []
    dest = Path('../../tmp/cc/codex920') / f'early920_{args.seed}.jsonl'
    with dest.open('x', encoding='utf8') as out:
        for row in cases(args.count, args.seed):
            print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
            data.append(row)
    report(data)
