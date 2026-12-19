"""Run 50, early upper gate. Factorial sensitivity; no playback corrections."""
from run50 import make, squad, r6, DEST, SEEDS
import math
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from collections import Counter
import argparse

def probe(task):
    bits,seed=task
    wide,outside,nearest,long=map(int,bits)
    b=make(seed=seed,legacy=True)
    b.cfg.update(reach=.2 if wide else .1,jump_in_area=not outside,
                 jump_priority=1-nearest,jump_range=2.3 if long else 2)
    b.run(330,pause=125)
    log=b.log
    def first(op,i):
        return next((round(x['t'],5) for x in log if x['event']==op and x.get('id')==i),None)
    kills=[x for x in log if x['event']=='kill' and x['id']<len(squad.DATA['spawns'])]
    pair=[round(x['t'],5) for x in kills[13:15]]
    # f660 paused, f661 running. Uniform 4fps with a one-frame bracket on each edge.
    edges=[(105.91+(i-662)/4,105.91+(i-660)/4) for i in (668,672)]
    match=len(pair)==2 and all(lo<=t<=hi for (lo,hi),t in zip(edges,pair))
    return dict(bits=bits,seed=seed,t=b.t,kill_pair=pair,match=match,
                kills=[(x['id'],x['source']) for x in kills[13:15]],
                block13=first('block',13),block19=first('block',19),
                burst15=first('burst',15),kill19=first('kill',19),
                leak=b.leaks[:1],errors=b.errors[:1])

def phase_probe(task):
    mode,seed=task
    b=make(seed=seed,legacy=True)
    def scan(u):
        origin=0 if mode.startswith('global') else u['deployed']
        period=1 if mode=='every' else 3
        offset=0 if period==1 else int(mode[-1])
        slot=math.floor(((b.t-origin+1e-7)*30-offset)/period)
        if slot<=u.get('_block_slot',-1):
            return False
        u['_block_slot']=slot
        return True
    if mode!='default':
        b.scan_due=scan
    b.run(330)
    return dict(mode=mode,seed=seed,t=b.t,done=b.done,life=b.life,kills=b.kills,
                leak=b.leaks[:1],errors=b.errors[:1],
                events=[x for x in b.log if x['event'] in ('block','kill','burst') and 103<=x['t']<=130],
                counters=[(x['t'],x['id']) for x in b.log if x['event']=='kill' and x['id']<len(squad.DATA['spawns'])])

def follow(task):
    key,seed=task
    b=make(key,seed,legacy=True)
    b.cfg['jump_priority']=1
    b.run(330)
    return dict(profile=key,seed=seed,life=b.life,done=b.done,kills=b.kills,t=b.t,
                leak=b.leaks[:1],errors=b.errors[:1],
                counters=[(x['t'],x['id']) for x in b.log if x['event']=='kill' and x['id']<len(squad.DATA['spawns'])])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--follow',action='store_true')
    p.add_argument('--phase',action='store_true')
    args=p.parse_args()
    if args.phase:
        modes=('default','local1','local2','global0','global1','global2','every')
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            rows=list(pool.map(phase_probe,[(k,s) for k in modes for s in SEEDS]))
        r6.save(DEST/'phase.json',rows,True)
        for k in modes:
            print(k,Counter((round(r['t'],3),r['kills']) for r in rows if r['mode']==k))
        raise SystemExit
    if args.follow:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            rows=list(pool.map(follow,[(k,s) for k in ('wide_chain','contact') for s in SEEDS]))
        r6.save(DEST/'follow.json',rows,True)
        raise SystemExit
    keys=[''.join(x) for x in product('01',repeat=4)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows=list(pool.map(probe,[(k,s) for k in keys for s in SEEDS]))
    r6.save(DEST/'gate.json',rows,True)
    for k in keys:
        g=[r for r in rows if r['bits']==k]
        print(k, Counter((tuple(r['kill_pair']),r['block13'],r['block19'],r['kill19'] is not None) for r in g).most_common(3))

