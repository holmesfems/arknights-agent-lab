"""Keep the reliable first cast. Bring the next two casts up to SP readiness."""
from single_gate import chart, setup, branch, trial, TIMES, HERE, json, Counter, ProcessPoolExecutor

def batch(seed):
    a=chart(104,(6,2),(5,0),143.5,150.65,stone_t=108.5)
    ts={42:152.5,45:159,46:159.6,50:181,74:265.2}
    a=[dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a) if i!=47]
    out=[]
    for second in (103.3,104):
        q=[dict(e,t=second if i==27 else second+0.3+70 if i==47 else e['t']) for i,e in enumerate(a)]
        b=setup(q,seed)
        if b.run(500,pause=139)==b:
            b=branch(b,21,False)
        for mag in (142,142.75,143.5):
            if b.errors or b.leaks:
                c=b
            else:
                z=[dict(e,t=mag if i==40 else mag+15.5 if i==45 else e['t']) for i,e in enumerate(q)]
                c=b.fork(dict(b.plan,events=z))
                if c.run(500,pause=147)==c:
                    c=trial(c,*TIMES[79],3.97,.6,0,.18,1.13,resume=True,return_failure=True)
                    if c is None:
                        out.append([seed,second,mag,150.55,'no coin'])
                        continue
                    if not c.errors and not c.leaks:
                        c.shape='tile'
                        if c.run(500,pause=176)==c:
                            c.shape='base'
                            c.run(500,pause=250)
            out.append([seed,second,mag,round(c.t,3),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3100,3124)),[])
    (HERE/'close93.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for key in sorted(set(tuple(r[1:3]) for r in data)):
        g=[r for r in data if tuple(r[1:3])==key]
        print(key,[sum(r[3]>t for r in g) for t in (140,160,175,200,220,249)],Counter(r[4] for r in g))
