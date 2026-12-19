"""Vary first stone after the stamp, before #38 reaches the exit."""
from late98 import *

def chart100():
    a=timing()
    a[45]=dict(a[45],pos=[6,0],t=162.5)
    a[48]=dict(a[48],pos=[7,0],t=180.7)
    a[52]=dict(a[52],pos=[3,0],t=196.1)
    return a

def start100(seed):
    a=chart100()
    b=replay82(sorted(a,key=lambda e:e['t']),seed)
    b.shape='tile'
    if b.run(500,pause=158)!=b:return None
    c=b.fork(dict(b.plan,events=path(a,(53,57,59,61,62))))
    if c.run(500,pause=184)!=c:return None
    c.cfg=dict(c.cfg,coin_radius=4,coin_projectile=.4)
    return c

def variants(a,x,y,t):
    z=a.copy()
    if x==3:z[52]=dict(a[52],pos=[9,5])
    if t>187.9:z[51]=dict(z[51],pos=[x,y],t=t)
    q=path(z,(53,57,59,61,62))
    if t<188:q.append(dict(a[51],pos=[x,y],t=t))
    return sorted(q,key=lambda e:e['t'])

def batch(seed):
    a=chart100()
    c=start100(seed)
    if c is None:return []
    out=[]
    for x,y in [(3,0),(4,0),(7,0),(8,0),(7,1),(9,3),(9,5)]:
        for t in (185.5,187.8,189.3,191.9):
            d=c.fork(dict(c.plan,events=variants(a,x,y,t)))
            d.run(500,pause=231)
            out.append([seed,(x,y,t),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                        [(round(e['t'],3),e['id'],e['target']) for e in d.log if e['event']=='coin' and e['t']>178]])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3100,3116)),[])
    (HERE/'gate100.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (230,220,215,210,200)],k,Counter(x[3] for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:8]:print(row)
