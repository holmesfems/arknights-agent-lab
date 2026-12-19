"""Timing sensitivity at fixed script. Uniform for every coin carrier."""
from run50_pair import start, measure, branch, DEST, r6, ProcessPoolExecutor, SEEDS
from collections import Counter
from itertools import product

def trial(task):
    seed,frames,flight=task
    b=start(seed)
    b.hold=frames/30-.5
    b.cfg.update(coin_interval=frames/30,coin_projectile=flight)
    a=measure(b,True)
    return dict(seed=seed,frames=frames,flight=flight,match=a['ok'],win=a['win'],stop=a['t'],
                shots=[(e['id'],e['t'],e['target']) for e in a['trace'] if e['event']=='coin'])

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(trial,product(SEEDS,(51,56,60),(.40,.55))))
    r6.save(DEST/'pair_sensitivity.json',rows,True)
    for k in product((51,56,60),(.40,.55)):
        g=[x for x in rows if (x['frames'],x['flight'])==k]
        print(k,Counter((x['match'],x['win'],x['stop']<245) for x in g))

