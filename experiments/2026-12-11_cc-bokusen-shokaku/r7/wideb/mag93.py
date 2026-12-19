"""Measure unassisted time to leak around A85 with two Magallan activations."""
from close93 import chart, setup, branch, trial, TIMES, HERE, json, Counter, ProcessPoolExecutor

def batch(job):
    seed,first=job
    a=chart(104,(6,2),(5,0),142,150.65,stone_t=108.5)
    ts={21:first,42:152.5,45:157.5,46:159.6}
    a=[dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a) if i<47]
    out=[]
    try:b=setup(a,seed)
    except ValueError as err:return [[seed,first,None,0,str(err),[]]]
    if b.run(500,pause=139)!=b:
        return [[seed,first,None,round(b.t,3),b.errors[0]['reason'] if b.errors else b.leaks[0]['id'],[]]]
    b=branch(b,21,False)
    for mag in (141.5,142,142.5,143,143.5):
        z=[dict(e,t=mag if i==40 else mag+15.5 if i==45 else e['t']) for i,e in enumerate(a)]
        c=b.fork(dict(b.plan,events=z))
        if c.run(500,pause=147)==c:
            c=trial(c,*TIMES[79],3.97,.6,0,.18,1.13,resume=True,return_failure=True)
            if c is None:
                out.append([seed,first,mag,150.55,'no coin',[]])
                continue
            if not c.errors and not c.leaks:
                c.shape='tile'
                c.run(500,pause=185)
        out.append([seed,first,mag,round(c.t,3),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok',
                    [round(r['t'],3) for r in c.log if r['event']=='stone' and r['t']>159]])
    return out

if __name__=='__main__':
    from itertools import product
    from statistics import median
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,product(range(3100,3116),(73,74,74.5,75,75.96,76.5,77,78))),[])
    (HERE/'mag93.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for f,m in set((r[1],r[2]) for r in data if r[2]):
        g=[r for r in data if r[1:3]==[f,m]]
        scores.append((sum(r[3]>175.5 for r in g),median(r[3] for r in g),f,m,Counter(r[4] for r in g)))
    for s in sorted(scores,reverse=True)[:10]:print(s)
