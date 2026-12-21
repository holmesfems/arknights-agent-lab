"""Try linked top-lane stones after the DP pickup at 270.8 s, offline only.

Use paired RNG from the pre-Ines board and give every variant the same
four DP actually seen at t=271 in the first four 900 runs that got there.
Digits in a pattern indicate x at y=0. A dash skips the deployment.
"""
import argparse
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from own340_sim.loop900_at280 import LAST, SAIL, alive, late_board, mid_start, move, stone

OUT = Path('../../tmp/cc/codex920')
TIMES = (271.1, 275.45, 280.15)


def compare(s, code):
    events = [e for e in LAST if e['t'] > s.t]
    for t, x in zip(TIMES, '-3-' if code == 'now' else code, strict=True):
        if x != '-':
            events.append(stone(275.25 if code == 'now' else t, int(x), 0))
    d = move(s, sorted(events, key=lambda a: a['t']), 450, lambda b: setattr(b, 'dp', 4))
    log = [e for e in d.log if e['t'] > s.t]
    return dict(t=round(d.t, 3), k=d.kills, win=d.victory(),
                err=d.errors[0]['reason'] if d.errors else None,
                leak=d.leaks[0]['id'] if d.leaks else None,
                tries=[(a['pos'][0], a['dp'], a['why']) for a in log if a['event']=='try10'],
                slow=[(round(a['t'], 2), a['id']) for a in log if a['event']=='slow'],
                sail=next((a['t'] for a in log if a['event']=='deploy' and a['name']==SAIL), None),
                dp=[e['before']['dp'] for e in d.actions if 300 < e['action']['t'] < 304])


def trial(job):
    board, offset, count, start, keys = job
    mid = mid_start(board)
    rows = []
    for i in range(count):
        seed = start + offset*count + i
        s = late_board(board, seed, 24+(i+offset)%2, (219*i+123*offset)%800, mid, 271)
        if alive(s) and s.t == 271:
            rows.append(dict(board=board, seed=seed, k=s.kills, dp=s.dp,
                             rows={k: compare(s, k) for k in keys}))
    return rows


def report(rows):
    print('pairs', len(rows), '271s kills', Counter(r['k'] for r in rows))
    for k in rows[0]['rows']:
        a = [r['rows'][k] for r in rows]
        print(k, 'placed', Counter(sum(not why for _, _, why in v['tries']) for v in a),
              'reached', [sum(v['t'] >= t for v in a) for t in (280, 301, 321, 342)],
              'wins', sum(v['win'] for v in a), 'lowDP', sum(any(d < 15 for d in v['dp']) for v in a),
              'err', Counter(v['err'] for v in a if v['err']),
              'leak', Counter(v['leak'] for v in a if v['leak']).most_common(3), flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('label')
    cli.add_argument('seed', type=int)
    cli.add_argument('count', type=int)
    cli.add_argument('--keys', nargs='+', default=['now', '-3-', '13-', '23-', '12-', '32-', '132'])
    cli.add_argument('--limit', type=int, default=None)
    cli.add_argument('--workers', type=int, default=2)
    opt = cli.parse_args()
    selected = [r['seed'] for r in map(json.loads, (OUT/'mid_firstcheck.jsonl').read_text(encoding='utf8').splitlines())
                if r['first']==163.87 and r['t']>249.05 and r['dp']==12 and r['second']==225
                and r['asc']==200.6 and not r['extra']]
    jobs = [(b, j, opt.count, opt.seed, opt.keys) for j, b in enumerate(selected[:opt.limit])]
    results = []
    with (OUT / f'combo_{opt.label}.jsonl').open('x', encoding='utf8') as out, Pool(opt.workers) as pool:
        for batch in pool.imap(trial, jobs):
            for row in batch:
                print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
                results.append(row)
    if results:
        report(results)
