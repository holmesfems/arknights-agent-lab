"""Compare cage and dive outcomes before the pre-coin Magallan decision."""
from return94 import chart,setup,branch,trial,TIMES,HERE,json,Counter,ProcessPoolExecutor

def batch(seed):
    a=chart(104,(6,2),(5,0),143.5,150.65,stone_t=108.5)
    ts={42:152.5,43:153.8,44:154.15,45:159,46:159.6}
    a=[dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a) if i<47]
    b=setup(a,seed)
    assert b.run(500,pause=139)==b
    b=branch(b,21,False)
    assert b.run(500,pause=139.81)==b
    captures=[[round(r['t'],2),r['pos'],r['ids']] for r in b.log if r['event']=='capture' and r['t']>110]
    fish=[[i,*[round(v,2) for v in e['pos']],e['hidden'],round(e['hp'])] for i,e in b.enemies.items() if i in (18,19,76)]
    result=[]
    for m in (140,141,142,143.5):
        q=sorted([dict(e,t=m) if i==40 else e for i,e in enumerate(a)],key=lambda e:e['t'])
        c=b.fork(dict(b.plan,events=q))
        if c.run(500,pause=147)==c:
            c=trial(c,*TIMES[79],3.97,.6,0,.18,1.13,resume=True,return_failure=True)
            if c is None:
                result.append([m,150.55,'no coin']);continue
            if not c.errors and not c.leaks:
                c.shape='tile'
                c.run(500,pause=180)
        result.append([m,round(c.t,2),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'])
    return dict(seed=seed,kills=b.kills,captures=captures,fish=fish,result=result)

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(batch,range(3100,3132)))
    (HERE/'middle95.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    print(Counter((x['kills'],tuple((a[0],round(a[1]),round(a[2])) for a in x['fish'])) for x in data))
    for rows in zip(*(x['result'] for x in data)):
        print(rows[0][0],Counter(r[-1] for r in rows),sum(r[1]<155 for r in rows))
