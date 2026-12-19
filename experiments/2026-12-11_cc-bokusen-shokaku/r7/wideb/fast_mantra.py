"""Use a single upper gate and move Mantra relative to the early cage."""
from fast_cage import *
def sweep(seed):
    a=plan86()
    try:b=replay82(a,seed)
    except AssertionError:return [[seed,None,None,0,'opening']]
    if b is None:return [[seed,None,None,0,'coin']]
    b.shape='tile'
    if b.run(500,pause=174.99)!=b:return [[seed,None,None,b.t,b.leaks or b.errors]]
    b.shape='base'
    out=[]
    for mt in (175.1,176.5,178,179.5,181,182.5,184):
        q=sorted([dict(e,t=mt) if i==49 else e for i,e in enumerate(a)],key=lambda e:e['t'])
        c=b.fork(dict(b.plan,events=q))
        if c.run(500,pause=198.1)!=c:
            out.append([seed,mt,None,c.t,c.errors[0]['reason'] if c.errors else c.leaks[0]['id']])
            continue
        for mag in (198.7,202.5):
            p=sorted([dict(e,t=mag) if i==55 else e for i,e in enumerate(q)],key=lambda e:e['t'])
            d=c.fork(dict(c.plan,events=p))
            d.run(500,pause=294.3)
            out.append([seed,mt,mag,d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(sweep,range(3100,3132)),[])
    (HERE/'fast_mantra.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(str(x[-1]) for x in data if x[1]),sorted(data,key=lambda x:-x[3])[:8])
