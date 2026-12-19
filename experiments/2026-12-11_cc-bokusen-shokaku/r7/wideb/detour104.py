from wall104 import *
def lead(seed,mode='base'):
 c=begin(seed,mode)
 if not c:return
 q=tail(188,191.4,(8,0),214.5)
 d=c.fork(dict(c.plan,events=q));d.cfg=dict(c.cfg,coin_radius=3.97,coin_projectile=.18)
 if d.run(500,pause=199)==d:return d

def route(p,t,x):
    q=[e for e in tail(188,191.4,(8,0),214.5) if e['t']<204]
    a=chart100()
    if p:q.append(dict(a[54],t=204.55,pos=list(p)))
    if t:q.append(dict(a[54],t=t,pos=[x,0]))
    q.append(dict(a[53],pos=[5,0],t=208.65))
    q.append(dict(a[54],pos=[8,0],t=214.5))
    return sorted(q,key=lambda e:e['t'])
def batch(seed):
    c=lead(seed)
    if c is None or c.run(500,pause=204)!=c:return []
    out=[]
    for p in ((9,5),(6,0),(7,0),()):
        for t,x in [(0,0),(209,6),(209,7),(209,9),(210.3,6),(210.3,7),(210.3,9)]:
            d=c.fork(dict(c.plan,events=route(p,t,x)))
            d.run(500,pause=247)
            out.append([seed,(p,t,x),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3140,3156)),[])
    (HERE/'detour104.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (245,235,230,225)],k,Counter(x[3] for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:9]:print(row)
