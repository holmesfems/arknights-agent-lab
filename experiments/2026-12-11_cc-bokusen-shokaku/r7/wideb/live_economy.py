"""Test whether the recorded DP at 108s allows a reduced set of stones."""
from live_compare import *
from dp_panel import ProcessPoolExecutor,Counter
from itertools import combinations
def prefix(k):
    a=[x for x in rows(k) if x['op'] not in ('run','until')][:32]
    return dict(T,events=[dict(e,t=a[i]['game_t']) if i<len(a) else dict(e,t=109.8) if i==32 else e for i,e in enumerate(T['events'])])
def test(job):
    k,s=job
    p=prefix(k)
    b=start(p,s,'launch')
    if b.run(500,pause=109.25)!=b:return []
    out=[]
    for n in [1,2,3]:
        for omit in combinations(range(32,38),n):
            for shift in [0,1,2]:
                a=[dict(e,t=round(e['t']+shift,7)) if 33<=i<=36 else dict(e,t=109.8) if i==32 else dict(e,t=141) if i==38 else e for i,e in enumerate(p['events']) if i not in omit]
                c=b.fork(dict(b.plan,events=a))
                c.run(500,pause=181)
                out.append((k,s,omit,shift,c.t,c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        data=sum(pool.map(test,[(k,s) for k in [59,60] for s in [0,1791,1825]]),[])
    (HERE/'live_economy.json').write_text(json.dumps(data),'utf8')
    print(Counter(r[-1] for r in data),sorted(data,key=lambda x:-x[4])[:4])
