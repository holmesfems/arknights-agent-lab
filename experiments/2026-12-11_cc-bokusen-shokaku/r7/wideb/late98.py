"""Check late stone availability under full tile exclusion and A98 timing."""
from side96 import *

def timing(m=137.5):
    return [dict(e,t={40:m,50:186.5,55:m+45.4}.get(i,e['t'])) for i,e in enumerate(plan())]

def path(a,skip=()):
    return side([e for i,e in enumerate(a) if i not in skip],166.5)

def batch(seed):
    a=timing()
    q=sorted(a,key=lambda e:e['t'])
    b=replay82(q,seed)
    b.shape='tile'
    if b.run(500,pause=161)!=b:return []
    c=b.fork(dict(b.plan,events=path(a)))
    if c.run(500,pause=191)!=c:return [[seed,[],round(c.t,3),str(c.errors or c.leaks)[:80]]]
    out=[]
    for skip in ((),(61,),(53,61),(53,), (53,54,61),(54,61)):
        for extra in ((),(57,),(57,59),(57,59,62)):
            d=c.fork(dict(c.plan,events=path(a,skip+extra)))
            d.run(500,pause=249)
            out.append([seed,skip+extra,round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3100,3116)),[])
    (HERE/'late98.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(tuple(r[1]) for r in data):
        g=[r for r in data if tuple(r[1])==k]
        scores.append(([sum(x[2]>t for x in g) for t in (240,230,220,210,200)],k,Counter((x[2],x[3]) for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:8]:print(row)
