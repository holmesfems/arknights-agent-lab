"""A100 paired bait with an optional re-link and diagonal route uncertainty."""
from gate100 import *

def again(a,t):
    q=path(a,(53,57,59,61,62))
    if t:
        q.extend([dict(op='device',value='RemoveStone',pos=[2,0],t=t-.11,cost=0),
                  dict(a[46],pos=[2,0],t=t)])
    return sorted(q,key=lambda e:e['t'])

def batch(seed):
    a=chart100()
    b=replay82(sorted(a,key=lambda e:e['t']),seed)
    b.shape='tile'
    if b.run(500,pause=158)!=b:return []
    c=b.fork(dict(b.plan,events=again(a,0)))
    if c.run(500,pause=161)!=c:return []
    out=[]
    for mode in ('base','single','diagonal'):
        h=c.fork(c.plan)
        if mode!='base':
            for e in h.enemies.values():diagonal(e)
        if mode=='single':h.shadow=h.shadow-h.units['イネス']['area']
        h.cfg=dict(h.cfg,coin_radius=4,coin_projectile=.4)
        if h.run(500,pause=170)!=h:
            out.extend([[seed,(mode,t),round(h.t,3),h.leaks[0]['id'] if h.leaks else 'error',None] for t in (0,170.8,171.7,172.5,173.6)])
            continue
        for t in (0,170.8,171.7,172.5,173.6):
            d=h.fork(dict(h.plan,events=again(a,t)))
            d.run(500,pause=221)
            out.append([seed,(mode,t),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                        next((x.get('auto') for x in d.checks if x['t']==t),None)])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3100,3116)),[])
    (HERE/'again100.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for k in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==k]
        print(k,[sum(x[2]>t for x in g) for t in (175,185,200,210,220)],Counter(x[3] for x in g).most_common(2),sum(x[4]==(3,0) for x in g))
