from wall104 import *
def path105(mag,p,t):
    a=tail(181,190.8,(8,0),214.5)
    q=[dict(e,t=mag) if e['t']==202.5 else dict(e,t=t,pos=list(p)) if e['t']==208.65 else e for e in a if e['t']!=214.5 or p==(5,0)]
    return sorted(q,key=lambda e:e['t'])
def batch(seed):
    c=begin(seed,'base')
    if c is None:return []
    c.cfg=dict(c.cfg,coin_radius=3.97,coin_projectile=.18)
    d=c.fork(dict(c.plan,events=path105(202.5,(5,0),208.65)))
    if d.run(500,pause=202)!=d:return []
    out=[]
    for m in (202.5,204.3,205.5,206.5,208,210,212,214):
        for p,t in [((7,0),204.8),((7,0),208.65),((7,1),206),((5,0),208.65)]:
            h=d.fork(dict(d.plan,events=path105(m,p,t)))
            h.run(500,pause=246)
            out.append([seed,(m,p,t),round(h.t,3),h.errors[0]['reason'] if h.errors else h.leaks[0]['id'] if h.leaks else 'ok',h.kills])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3140,3156)),[])
    (HERE/'stretch105.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (245,235,230,225,220)],k,Counter(x[3] for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:9]:print(row)
