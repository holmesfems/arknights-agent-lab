from mantra103 import *
def tail(m,i,pos,t):
    q=[e for e in schedule(m,i) if e['t']<213]
    if pos:q.append(dict(chart100()[54],pos=list(pos),t=t))
    return sorted(q,key=lambda e:e['t'])
def batch(seed):
    c=begin(seed,'base')
    if c is None:return []
    c.cfg=dict(c.cfg,coin_radius=3.97,coin_projectile=.18)
    out=[]
    for m,i in ((181,190.8),(189,190.8),(188,191.4),(189,191.7)):
        d=c.fork(dict(c.plan,events=schedule(m,i)))
        if d.run(500,pause=212)!=d:continue
        for pos,t in [((),0),((9,0),212.4),((9,0),214.5),((8,0),212.4),((7,0),212.4),((7,0),214.5),((8,0),214.5),((8,0),216.6),((7,0),216.6),((9,5),212.4)]:
            h=d.fork(dict(d.plan,events=tail(m,i,pos,t)));h.run(500,pause=246)
            out.append([seed,(m,i,pos,t),round(h.t,3),h.errors[0]['reason'] if h.errors else h.leaks[0]['id'] if h.leaks else 'ok',h.kills,
              next((x['t'] for x in h.stage.events if x['op']=='wall_removed' and x['t']>220),None)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3140,3156)),[])
    (HERE/'wall104.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (240,230,225,220)],k,Counter(x[3] for x in g).most_common(2)))
    for row in sorted(scores,reverse=True)[:10]:print(row)
