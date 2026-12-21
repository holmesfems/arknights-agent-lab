"""Extra stone or a temporary Chilchuck at Ethan S2, using DP 8 at 280.

Fork on the same board for each variant. An alternative test uses the
historical #34 board already at the exit, reported separately.
"""
import argparse
from collections import Counter
from copy import copy
from functools import lru_cache
import json
from multiprocessing import Pool
from pathlib import Path

from own340_sim.loop920_direct import BOARDS, LAST, alive, dep, mid_start, move, opening, ret, start, stone
from own340_sim.loop_lower import FasterRecovery
from own340_sim.trag289_board import make, order
from v2_sim import CHIL, SAIL, WANG


@lru_cache(None)
def forward_fish():
    a = make(30178)
    a.dp = 9
    s = move(a, order(252.3), 278.9, lambda b:b.rng.seed(46087))
    assert s.t == 278.9 and 34 in s.enemies
    return s


def late_board(board, seed, dp, phase, mid=None, fork=280.1):
    if board == 0:
        def setup(a):
            a.rec = FasterRecovery(a.rec.at, phase)
            a.rng.seed(seed)
        s = move(forward_fish(), [e for e in LAST if 278.9 < e['t'] <= 280], 280.1, setup)
    else:
        base = copy(start(board) if mid is None else mid)
        base.rec = FasterRecovery(base.rec.at, phase)
        a = opening(base, dp, seed, 'ines')
        if not alive(a) or a.t < 266.9:
            return a
        s = move(a, [e for e in LAST if a.t < e['t'] <= fork], fork)
    return s


def route(s, key, dp=8):
    a = [e for e in LAST if e['t'] > s.t]
    if key.startswith('stone'):
        tile, _, when = key.partition('@')
        x = int(tile[-1])
        t = float(when or '280.15')
        assert t > s.t
        a.append(stone(t,x,0))
    if key.startswith('chil'):
        pos = (3,0) if key=='chil30' else (7,1)
        if pos in s.reserved() or s.ready.get(CHIL,0)>s.t:
            return None
        a = [e for e in a if e['t'] != 291.5]
        a.extend([ret(280.15, WANG),dict(dep(280.24,CHIL,pos),facing='right' if pos==(3,0) else 'up'),
                  ret(291.5,CHIL)])
    if key == 'early':
        a = [dict(e,t=298.9) if e['t']==301 else e for e in a]
    d = move(s, sorted(a,key=lambda e:e['t']),450,lambda b:setattr(b,'dp',dp))
    log = [e for e in d.log if e['t']>s.t]
    stones = [e['pos'] for e in log if e['event']=='stone_placed']
    deploy = [e['name'] for e in log if e['event']=='deploy']
    if key.startswith('stone') and not stones:
        return None
    return dict(t=round(d.t,3), k=d.kills, win=d.victory(), actual=key,
                err=d.errors[0]['reason'] if d.errors else None,
                leak=d.leaks[0]['id'] if d.leaks else None, stones=stones,
                slow=sorted({e['id'] for e in log if e['event']=='slow'}),
                sail=SAIL in deploy, chil=CHIL in deploy,
                dp=[e['before']['dp'] for e in d.actions if 298.5 < e['action']['t'] < 304])


def trial(job, mid=None):
    board, seed, dp, phase, keys = job
    before = any('@' in key for key in keys)
    if before:
        assert board and all(key.startswith('stone') for key in keys)
    fork, observed = (275.1,6) if before else (280.1,8)
    s = late_board(board,seed,dp,phase,mid,fork)
    rows = {}
    if alive(s) and s.t==fork:
        rows['base'] = route(s,'base',observed)
        for key in keys:
            rows[key] = route(s,key,observed) or rows['base']
    return dict(board=board,seed=seed,dp=dp,phase=phase,t=s.t,k=s.kills,model_dp=s.dp,rows=rows)


def from_mid(jobs):
    mid = mid_start(jobs[0][0])
    return [trial(job, mid) for job in jobs]


def report(results):
    g = [x['rows'] for x in results if x['rows']]
    if not g:
        return
    for key in g[0]:
        a = [x[key] for x in g]
        print(key,len(a),sum(x['actual']==key for x in a),[sum(x['t']>=t for x in a)
              for t in (291.5,301,321,342)],sum(x['win'] for x in a),
              Counter(x['err'] for x in a if x['err']),Counter(x['leak'] for x in a if x['leak']).most_common(3),
              flush=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('label')
    cli.add_argument('seed',type=int)
    cli.add_argument('count',type=int)
    cli.add_argument('--boards',type=int,nargs='+',default=BOARDS)
    cli.add_argument('--keys',nargs='+',default=['stone1','stone2','stone3','chil30','chil71','early'])
    cli.add_argument('--workers',type=int,default=2)
    cli.add_argument('--mid', type=Path, help='mid_firstcheck output for separate 249 s boards')
    opt=cli.parse_args()
    jobs=[(b,opt.seed+i,24+(i+j)%2,(i*219+j*123)%800,opt.keys)
          for i in range(opt.count) for j,b in enumerate(opt.boards)]
    if opt.mid:
        selected = [r['seed'] for r in map(json.loads,opt.mid.read_text(encoding='utf8').splitlines())
                    if r['first']==163.87 and r['t']>249.05 and r['dp']==12 and r['second']==225
                    and r['asc']==200.6 and not r['extra']]
        jobs = [[(b,opt.seed+j*opt.count+i,24+(i+j)%2,(i*219+j*123)%800,opt.keys)
                 for i in range(opt.count)] for j,b in enumerate(selected)]
    path=Path('../../tmp/cc/codex920') / f'at280_{opt.label}.jsonl'
    results=[]
    with path.open('x',encoding='utf8') as out,Pool(opt.workers) as pool:
        for result in pool.imap(from_mid if opt.mid else trial,jobs):
            for row in result if opt.mid else [result]:
                print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
                results.append(row)
    report(results)
