"""A98b-d actual inputs, including unintended drone. Local coin sensitivity."""
from late98 import *

def observed(seed=3106):
    a=timing()
    b=replay82(sorted(a,key=lambda e:e['t']),seed)
    b.shape='tile'
    if b.run(500,pause=161)!=b:return []
    a[52]=dict(a[52],pos=[3,0],t=196.1)
    a[54]=dict(a[53],t=200.2,pos=[8,0])
    q=[e for e in path(a,(53,56,57,59,61)) if e['t']<=200.2]
    for t in (204.41,208.51):
        q.extend([dict(op='device',value='RemoveStone',pos=[2,0],t=t-.11,cost=0),
                  dict(a[46],pos=[2,0],t=t)])
    c=b.fork(dict(b.plan,events=sorted(q,key=lambda e:e['t'])))
    if c.run(500,pause=184)!=c:return []
    out=[]
    for r,flight in [(3.75,.55),(3.97,.18),(4,.18),(4,.4)]:
        d=c.fork(c.plan)
        d.cfg=dict(d.cfg,coin_radius=r,coin_projectile=flight)
        d.run(500,pause=218)
        out.append([seed,r,flight,round(d.t,3),d.errors[:1],
                    [(round(e['t'],3),e['name']) for e in d.deaths if e['t']>197],
                    [(e['t'],e['id'],e['target']) for e in d.log if e['t']>195 and e['event']=='coin']])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(observed,range(3100,3116)),[])
    (HERE/'observed98.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for r,f in sorted(set(tuple(x[1:3]) for x in data)):
        rows=[x for x in data if x[1:3]==[r,f]]
        print(r,f,len(rows),sum(bool(x[4]) for x in rows))
        for name,lo,hi in [('イネス',199.1,199.9),('トラゴーディア',204.3,208.4),('ウァン',208.4,212.65)]:
            print(name,Counter(t for x in rows for t,n in x[5] if n==name),sum(any(n==name and lo<t<hi for t,n in x[5]) for x in rows))
