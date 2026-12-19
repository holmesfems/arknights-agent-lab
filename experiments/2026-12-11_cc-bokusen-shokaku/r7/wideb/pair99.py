"""Expose the first drone after both throwers are in range."""
from late98 import *

def batch(seed):
    a=timing()
    a[52]=dict(a[52],pos=[3,0])
    b=replay82(sorted(a,key=lambda e:e['t']),seed)
    b.shape='tile'
    if b.run(500,pause=158)!=b:return []
    out=[]
    for t in (159,161.8,162.5,163.1,164.5,165.8):
        for x,y in ((6,0),(6,1),(7,0)):
            z=a.copy()
            z[45]=dict(a[45],pos=[x,y],t=t)
            z[48]=dict(a[48],pos=[3,1],t=max(t+18.2,178.7))
            c=b.fork(dict(b.plan,events=path(z,(53,57,59,61))))
            c.run(500,pause=184)
            for r,f in [(3.75,.55),(4,.4)]:
                d=c
                if c.t>183.8 and not c.errors and not c.leaks:
                    d=c.fork(c.plan)
                    d.cfg=dict(d.cfg,coin_radius=r,coin_projectile=f)
                    d.run(500,pause=222)
                out.append([seed,(t,x,y,r),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                    [(round(e['t'],3),e['id'],e['target']) for e in d.log if e['event']=='coin' and e['t']>178],
                    [(e['t'],e['name']) for e in d.deaths if e['t']>178]])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3100,3116)),[])
    (HERE/'pair99.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append((sum(len(set(i for t,i,n in r[4] if n.startswith('ドローン')))==2 for r in g),
            [sum(x[2]>t for x in g) for t in (220,210,200,185)],k,Counter(x[3] for x in g).most_common(2)))
    for row in sorted(scores,reverse=True)[:12]:print(row)
