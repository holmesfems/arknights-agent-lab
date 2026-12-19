"""Recycle only the empty-side manual stone, never the occupied enemy tile."""
from side96 import *

def again(a,t):
    q=side(a,166.5)
    q=[dict(e,t=186.55) if e==a[50] else e for e in q]
    if t:
        q.extend([dict(op='device',value='RemoveStone',pos=[2,0],t=t-.11,cost=0),
                  dict(a[46],pos=[2,0],t=t)])
    return sorted(q,key=lambda e:e['t'])

def batch(seed):
    a=plan()
    b=replay82(a,seed)
    b.shape='tile'
    b.run(500,pause=161)
    out=[]
    for mode in ('base','single'):
        if b.errors or b.leaks:continue
        c=b.fork(dict(b.plan,events=side(a,166.5)))
        if mode=='single':
            for e in c.enemies.values():diagonal(e)
            c.shadow=c.shadow-c.units['イネス']['area']
        if c.run(500,pause=170)!=c:continue
        for t in (0,170.8,171.7,172.4,173.7):
            d=c.fork(dict(c.plan,events=again(a,t)))
            if d.run(500,pause=176)==d:
                d.shape='base'
                d.run(500,pause=217)
            out.append([seed,mode,t,round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                        next((x.get('auto') for x in d.checks if x['t']==t),None)])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3100,3124)),[])
    (HERE/'repeat98.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for key in sorted(set(tuple(r[1:3]) for r in data)):
        g=[r for r in data if tuple(r[1:3])==key]
        print(key,len(g),sum(r[5]==(3,0) for r in g),[sum(r[3]>t for r in g) for t in (175,190,200,215)],Counter(r[4] for r in g))
