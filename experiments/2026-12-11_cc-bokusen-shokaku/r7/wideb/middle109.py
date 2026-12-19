from fish109 import *
def central(seed):
    b=replay82(variation(185,190.8),seed);b.shape='tile'
    b.cfg=dict(b.cfg,coin_radius=3.97,coin_projectile=.18)
    if b.run(500,pause=158)==b:return b
def cross(c,q,mode):
    b=c.fork(dict(c.plan,events=q))
    if b.run(500,pause=161)!=b:return b
    if mode=='single':
        for e in b.enemies.values():diagonal(e)
        b.shadow=b.shadow-b.units['イネス']['area']
    return b
def batch(seed):
    c=central(seed)
    if not c:return []
    out=[]
    for t in (158.35,159.6,160.5,161.3,162.1,162.9):
        q=sorted([dict(e,t=t) if e['t']==159.6 else e for e in variation(185,190.8)],key=lambda e:e['t'])
        b=cross(c,q,'single')
        if b.errors:continue
        if b.run(500,pause=163)!=b:continue
        if b.pending_stones:continue
        for pos in ((),(3,3),(3,2),(6,1),(7,1),(1,0)):
            u=stones(q,[(max(164.2,t+4.2),pos)]) if pos else q
            d=b.fork(dict(b.plan,events=u));d.run(500,pause=222)
            if d.errors or d.pending_stones:continue
            out.append([seed,(t,pos),d.t,d.leaks[0]['id'] if d.leaks else 'ok',d.kills,next((e['t'] for e in d.log if e['event']=='kill' and e['id']==38),None)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3140,3156)),[])
    (HERE/'middle109.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for k in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==k]
        print(k,len(g),[sum(x[2]>t for x in g) for t in (174,180,190,210)],Counter(x[3] for x in g).most_common(2))
