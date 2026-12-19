from wall104 import *
def moves(m,p,t,x):
    a=tail(m,190.8,(8,0),214.5)
    z=[e for e in a if e['t'] not in (192,208.65,214.5)]
    if p:z.append(dict(chart100()[51],pos=list(p)))
    z.append(dict(chart100()[53],t=t,pos=[6,1]))
    if x:z.append(dict(chart100()[54],t=x,pos=[8,0]))
    return sorted(z,key=lambda e:e['t'])
def batch(seed):
    c=begin(seed,'base')
    if c is None:return []
    c.cfg=dict(c.cfg,coin_radius=3.97,coin_projectile=.18)
    out=[]
    for m in (181,188):
        h=c.fork(dict(c.plan,events=moves(m,(),204.7,0)))
        if h.run(500,pause=191)!=h:continue
        for p in ((),(9,3),(9,5)):
            d=h.fork(dict(h.plan,events=moves(m,p,204.7,0)))
            if d.run(500,pause=204)!=d:continue
            for t in (204.7,208.65):
                for x in (0,210,214.5):
                    j=d.fork(dict(d.plan,events=moves(m,p,t,x)))
                    j.run(500,pause=247)
                    out.append([seed,(m,p,t,x),round(j.t,3),j.errors[0]['reason'] if j.errors else j.leaks[0]['id'] if j.leaks else 'ok',j.kills,
                        [e['t'] for e in j.log if e.get('id')==45 and e['event']=='slow']])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3140,3156)),[])
    (HERE/'pull105.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (245,235,230,225)],k,Counter(x[3] for x in g).most_common(3),g[0][5]))
    for row in sorted(scores,reverse=True)[:10]:print(row)
