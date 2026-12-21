"""Try a second tile immediately after stone 18 is blocked, before DP rises.

Primary outcome is survival to the Kal'tsit retreat. Compare branches on
the same board, including the earlier stone on (1,0) and the observed kill.
"""
import argparse
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import json

from own340_sim.loop900_ines import board, events, move, stone
from own340_sim.loop900_retry18 import active, first, mid, pre


def play(b, tile, when, s3):
    early = [dict(e, t=s3) if e['t'] == 181.64 else e for e in pre]
    if tile:
        early.append(stone(when, *tile))
    s = move(b, sorted(early, key=lambda e:e['t']), 186.8)
    placements = [(e['t'], e['pos']) for e in s.log if e['event']=='stone_placed' and 145 < e['t'] < 169]
    if tile and not placements:
        return None
    slow = sorted({e['id'] for e in s.log if e['event']=='slow' and 145 < e['t'] < 186.8})
    dp = [e['before']['dp'] for e in s.actions if e['action']['t']==171.03][:1]
    pos = [round(s.enemies[i]['pos'][0],2) if i in s.enemies else None for i in (60,19)]
    if active(s):
        s = move(s, first, 191, lambda a:setattr(a,'dp',14))
        dp.append(s.dp)
    if active(s):
        changes = {193.1:191.08 if s.dp>=15 else 193.1, 200.49:200, 200.6:200.1, 223.71:223.85}
        s = move(s, [dict(a,t=changes.get(a['t'],a['t'])) for a in mid+events(218.9,238.5)],238.6)
    return dict(placed=placements, dp=dp, slow=slow, fish=pos, t=round(s.t,3), k=s.kills,
                reach=active(s) and s.t==238.6, birds=[i for i in (42,43,44) if i in s.enemies],
                leak=s.leaks[0]['id'] if s.leaks else None, err=s.errors[0]['reason'] if s.errors else None)


def trial(job):
    seed, tests = job
    second = [111.45,111.52][seed % 2]
    b = board(seed, 6, second)
    start = sorted(events(136.2,145) + [stone(141.39,1,0)], key=lambda e:e['t'])
    b = move(b, start, 145)
    assert active(b) and b.t==145
    if (6,0) not in b.reserved():
        return dict(seed=seed,rows={})
    b.dp = 1
    b.rec.phase = (219*seed) % 800
    third = round(second+70.1,3)
    rows = {'base':play(b,None,None,third)}
    for key in tests:
        x,y,t = key.split(',')
        rows[key] = play(b,(int(x),int(y)),float(t),third) or rows['base']
    return dict(seed=seed,rows=rows)


def report(results):
    g = [r['rows'] for r in results if r['rows']]
    if not g:
        return
    for key in g[0]:
        a = [r[key] for r in g]
        print(key,len(a),sum(bool(x['placed']) for x in a),sum(60 in x['slow'] for x in a),
              [sum(x['t']>=t for x in a) for t in (191,210,225,238.6)],
              sum(x['reach'] and not x['birds'] for x in a),
              Counter(x['err'] for x in a if x['err']),flush=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('label')
    cli.add_argument('seed',type=int)
    cli.add_argument('count',type=int)
    cli.add_argument('--tests',nargs='+',default=['3,0,145.5','4,1,145.5','3,1,145.5','8,0,149.2','6,0,149.2'])
    cli.add_argument('--workers',type=int,default=2)
    opt=cli.parse_args()
    path=Path('../../tmp/cc/codex920') / f'alt18_{opt.label}.jsonl'
    results=[]
    with path.open('x',encoding='utf8') as out,Pool(opt.workers) as pool:
        for row in pool.imap(trial,[(i,opt.tests) for i in range(opt.seed,opt.seed+opt.count)]):
            print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
            results.append(row)
    report(results)
