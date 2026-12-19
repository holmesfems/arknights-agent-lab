"""Advance Magallan to get a binding pulse before the recorded A97 loss."""
from side96 import *

def batch(seed):
    a=plan()
    b=setup(a,seed)
    assert b.run(500,pause=135.5)==b
    out=[]
    for m in (135.75,136.5,137.5,138.5,143.5):
        q=sorted([dict(e,t={40:m,50:186.6,55:m+45.4}.get(i,e['t'])) for i,e in enumerate(a)],key=lambda e:e['t'])
        c=b.fork(dict(b.plan,events=q))
        assert c.run(500,pause=139)==c
        c=branch(c,21,False)
        assert c.run(500,pause=147)==c
        c=trial(c,*TIMES[79],3.97,.6,0,.18,1.13,resume=True,return_failure=True)
        if c is None:continue
        if not c.errors and not c.leaks:
            c.shape='tile'
            c.run(500,pause=161)
        for mode in ('base','single'):
            if c.errors or c.leaks:d=c
            else:
                d=c.fork(dict(c.plan,events=side(q,166.5)))
                if mode=='single':
                    for e in d.enemies.values():diagonal(e)
                    d.shadow=d.shadow-d.units['イネス']['area']
                if d.run(500,pause=176)==d:
                    d.shape='base'
                    d.run(500,pause=216)
            out.append([seed,m,mode,round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                        [x['t'] for x in d.log if x['event']=='stone' and 159<x['t']<180]])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3100,3116)),[])
    (HERE/'pulse98.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for key in sorted(set(tuple(r[1:3]) for r in data)):
        g=[r for r in data if tuple(r[1:3])==key]
        print(key,len(g),[sum(r[3]>t for r in g) for t in (160,175,190,200,215)],Counter(r[4] for r in g))
