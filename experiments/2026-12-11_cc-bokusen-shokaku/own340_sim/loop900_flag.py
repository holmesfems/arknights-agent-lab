"""Saileach S3 sensitivity for the 900 run that placed all three stones."""
import argparse
import json
from collections import Counter
from multiprocessing import Pool

from own340_sim.loop900_combo import OUT, LAST, SAIL, alive, late_board, mid_start, move, stone
from own340_sim.loop920_late import branch

STONE = (stone(271.1,1,0),stone(275.433333,3,0),stone(280.033333,2,0))


def trial(args):
    b, j, count, offset, times = args
    mid = mid_start(b)
    out = []
    for i in range(count):
        seed = offset + j*count + i
        s = late_board(b, seed, 24+(i+j)%2, (219*i+123*j)%800, mid, 271)
        if not alive(s) or s.t != 271:
            continue
        ops = [e for e in LAST if 271 < e['t'] < 301] + list(STONE)
        a = move(s, sorted(ops, key=lambda e:e['t']), 300.9, lambda z:setattr(z, 'dp', 4))
        placed = sum(e['event']=='try10' and e['t']>271 and not e['why'] for e in a.log)
        if not alive(a) or a.t < 300.9 or placed != 3:
            continue

        def prepare(z):
            z.stock_sp.add(SAIL)
            z.dp = 15

        d = move(a, [e for e in LAST if e['t']==301], min(times)-.1, prepare)
        if not alive(d) or SAIL not in d.units:
            continue
        lead = sorted((round(e['pos'][1], 3), k, round(e['hp'])) for k,e in d.enemies.items()
                      if abs(e['pos'][0]-4) <= .5 and e['pos'][1]<.5)
        out.append(dict(board=b, seed=seed, k271=s.kills, k=d.kills, dp=a.dp,
                        lead=lead[:3], rows=[branch(d,t,321) for t in times]))
    return out


def report(data, times):
    print('paired', len(data), 'kills', Counter(z['k'] for z in data), flush=True)
    for i, t in enumerate(times):
        rows = [z['rows'][i] for z in data]
        print(t, [sum(r['t']>=v for r in rows) for v in (312.5,321,342)],
              sum(r['win'] for r in rows), Counter(r['err'] for r in rows if r['err']),
              Counter(r['leak'] for r in rows if r['leak']).most_common(2), flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('label')
    cli.add_argument('seed', type=int)
    cli.add_argument('count', type=int)
    cli.add_argument('--times', type=float, nargs='+', default=[309,309.65,310,310.3,310.6,310.85,311.1,311.4])
    cli.add_argument('--workers', type=int, default=2)
    opt = cli.parse_args()
    selected = [r['seed'] for r in map(json.loads, (OUT/'mid_firstcheck.jsonl').read_text(encoding='utf8').splitlines())
                if r['first']==163.87 and r['t']>249.05 and r['dp']==12 and r['second']==225
                and r['asc']==200.6 and not r['extra']]
    jobs = [(b,j,opt.count,opt.seed,opt.times) for j,b in enumerate(selected)]
    results = []
    with (OUT / f'flag900_{opt.label}.jsonl').open('x', encoding='utf8') as out, Pool(opt.workers) as pool:
        for batch in pool.imap(trial, jobs):
            for row in batch:
                print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
                results.append(row)
    report(results,opt.times)
