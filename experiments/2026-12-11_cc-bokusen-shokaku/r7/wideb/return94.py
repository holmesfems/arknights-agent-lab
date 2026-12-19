"""Compare earlier Ines after the second coin at fixed Magallan 143.50."""
from close93 import chart, setup, branch, trial, TIMES, HERE, json, Counter, ProcessPoolExecutor
from front94 import diagonal

def batch(seed):
    a=chart(104,(6,2),(5,0),143.5,150.65,stone_t=108.5)
    ts={42:152.5,45:159,46:159.6,48:174.3,50:181,74:265.2}
    a=[dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a) if i!=47]
    b=setup(a,seed)
    assert b.run(500,pause=139)==b
    b=branch(b,21,False)
    assert b.run(500,pause=147)==b
    out=[]
    for t in (152.8,153.8,154.8,155.7):
        plan=[dict(e,t={43:t,44:t+.35}.get(i,e['t'])) for i,e in enumerate(a)]
        c=b.fork(dict(b.plan,events=plan))
        c=trial(c,*TIMES[79],3.97,.6,0,.18,1.13,resume=True)
        c.shape='tile'
        c.run(500,pause=160.9)
        for mode in ('original','diagonal','single_aura'):
            if c.errors or c.leaks:d=c
            else:
                d=c.fork(c.plan)
                if mode!='original':
                    for e in d.enemies.values():diagonal(e)
                if mode=='single_aura':d.shadow=d.shadow-d.units['イネス']['area']
                if d.run(500,pause=176)==d:
                    d.shape='base'
                    d.run(500,pause=250)
            out.append([seed,t,mode,round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                        [round(x['t'],2) for x in d.log if x['event']=='stone' and 159<x['t']<175]])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3100,3124)),[])
    (HERE/'return94.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for key in sorted(set(tuple(r[1:3]) for r in data)):
        g=[r for r in data if tuple(r[1:3])==key]
        print(key,[sum(r[3]>t for r in g) for t in (160,175,200,220,249)],Counter(r[4] for r in g).most_common(3))
