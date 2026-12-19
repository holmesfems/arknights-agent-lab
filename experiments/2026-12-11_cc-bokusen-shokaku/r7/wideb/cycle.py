"""Use a saved state before the third cage and score progress beyond the 220s print."""
from wait_stone import PLAN, WaitStone, HERE, json, ProcessPoolExecutor
from itertools import product
from collections import Counter


def variant(spec):
    trag, mantra, mag, drone, stone = spec
    events=[]
    for a in PLAN['events']:
        if a['t']==174.1666667:
            a=dict(a,t=trag)
        elif a['t']==184:
            a=dict(a,t=mantra)
        elif a['t']==194:
            a=dict(a,t=mag)
        elif a['t']==179.6:
            a=dict(a,pos=list(drone))
        elif a['t']==187:
            if stone==0:
                continue
            a=dict(a,t=stone)
        elif a['t']==215.5666667:
            continue
        events.append(a)
    return dict(PLAN,events=sorted(events,key=lambda a:a['t']))


def worker(args):
    seed,specs=args
    base=WaitStone(dict(PLAN,seed=seed))
    base.interval_f=9
    if base.run(500,pause=174.1) is not base:
        return [(base.t,base.kills,0,'prefix')]*len(specs)
    result=[]
    for s in specs:
        b=base.fork(dict(variant(s),seed=seed))
        r=b.run(500)
        result.append((round(b.t,3),b.kills,len(b.load.keys() & b.units.keys()),
                       b.leaks[0]['id'] if b.leaks else r['outcome']))
    return result


def rank(pool,seeds,specs):
    panel=list(pool.map(worker,[(seed,specs) for seed in seeds]))
    def score(rows):
        return (sum(t>=220 for t,*_ in rows),round(sum(t+2*k+3*n for t,k,n,_ in rows),2))
    return sorted([(score(r),s,r) for s,r in zip(specs,zip(*panel))],reverse=True)


if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        specs=list(product([174.1666667,176,178,180],[175,181,188,193],[190.3,197,202],
                            [(8,0),(6,1),(7,1)],[187]))
        top=rank(pool,range(40,48),specs)
        print(top[0],flush=True)
        mid=rank(pool,range(48,64),[(*s[:4],t) for _,s,_ in top[:5] for t in (0,182,187,193)])
        print(mid[0],flush=True)
        best=mid[0][1]
        check=rank(pool,range(136,200),[best])
        rows=check[0][2]
        print(Counter(a[-1] for a in rows),sum(a[0]>=200 for a in rows),max(rows))
        (HERE/'cycle.json').write_text(json.dumps(variant(best),ensure_ascii=False,indent=2),'utf8')
        (HERE/'cycle_results.json').write_text(json.dumps(dict(top=top,mid=mid,check=check)),'utf8')
