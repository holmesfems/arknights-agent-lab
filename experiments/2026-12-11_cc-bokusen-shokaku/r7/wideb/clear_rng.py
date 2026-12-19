"""Sensitivity of the first victory to one RNG stream or one button at a time."""
import random
from timing_panel import P, WaitStone, ProcessPoolExecutor, HERE, json, Counter

def replay(task):
    mode,value=task
    plan=dict(P,seed=136)
    if type(mode)==int:
        a=[dict(e) for e in P['events']]
        a[mode]['t']=round(a[mode]['t']+value/30,7)
        if a[mode]['t']<0 or any(x['t']>y['t'] for x,y in zip(a,a[1:])):return None
        plan['events']=a
    b=WaitStone(plan);b.interval_f=9
    if mode=='pull':b.pull_rng=random.Random('pull:'+str(value))
    if mode=='retain':b.rng=random.Random(value)
    r=b.run(500)
    return (mode,value,b.t,b.kills,r['outcome'],b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else None)

if __name__=='__main__':
    tasks=[(mode,s) for mode in ('pull','retain') for s in range(552,584)]
    tasks+=[(i,s) for i,e in enumerate(P['events']) if e['t'] in (70.35,81,108.5,109.65,109.8,109.95,114.5,140.39,141.3,154.5,178,185,203,248.06,267,281.75,294.3,308.3,318.22,357) for s in (-3,-1,1,3)]
    with ProcessPoolExecutor(9) as pool:
        rows=[r for r in pool.map(replay,tasks) if r]
    (HERE/'clear_rng.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    for mode in ('pull','retain',1,3):
        a=[r for r in rows if (r[0]==mode if type(mode)==str else type(r[0])==int and abs(r[1])==mode)]
        print(mode,Counter(r[4] for r in a),Counter(r[-1] for r in a).most_common(5))
