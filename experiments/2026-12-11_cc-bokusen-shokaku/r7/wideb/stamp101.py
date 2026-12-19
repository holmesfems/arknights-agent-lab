from again100 import *

def inputs(pos,late=True):
    a=chart100()
    a[45]=dict(a[45],pos=list(pos))
    a[48]=dict(a[48],pos=[7,0] if pos!=(7,0) else [6,1])
    q=[e for e in again(a,171) if e['t']<196]
    if late:
        for t in (196.21,213.11):
            q.extend([dict(op='device',value='RemoveStone',pos=[2,0],t=t-.11,cost=0),
                      dict(a[46],pos=[2,0],t=t)])
        q.extend([dict(a[54],t=200.45),dict(a[56],t=204.55),dict(a[53],t=208.65,pos=[5,0])])
    return sorted(q,key=lambda e:e['t'])

def batch(seed):
    a=chart100()
    b=replay82(sorted(a,key=lambda e:e['t']),seed)
    b.shape='tile'
    if b.run(500,pause=158)!=b:return []
    c=b.fork(dict(b.plan,events=inputs((6,0))))
    if c.run(500,pause=161)!=c:return []
    out=[]
    for mode in ('single','base'):
        h=c.fork(c.plan)
        if mode=='single':
            for e in h.enemies.values():diagonal(e)
            h.shadow=h.shadow-h.units['イネス']['area']
        h.cfg=dict(h.cfg,coin_radius=4,coin_projectile=.4)
        for pos in [(6,0),(6,1),(7,0),(7,1),(7,2),(8,0),(8,2)]:
            d=h.fork(dict(h.plan,events=inputs(pos)))
            d.run(500,pause=232)
            out.append([seed,(mode,pos),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                        [(round(e['t'],3),e['id'],e['target']) for e in d.log if e['event']=='coin' and e['t']>178],
                        [(round(e['t'],3),e['name']) for e in d.deaths if e['t']>=180],d.kills])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3116,3140)),[])
    (HERE/'stamp101.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for k in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==k]
        print(k,[sum(x[2]>t for x in g) for t in (175,185,200,210,220)],
              sum(len(set(i for t,i,n in r[4] if n.startswith('ドローン')))==2 for r in g),Counter(x[3] for x in g).most_common(3))
