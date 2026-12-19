from two102 import *

def batch(seed):
    a=chart100()
    b=replay82(sorted(a,key=lambda e:e['t']),seed)
    b.shape='tile'
    if b.run(500,pause=158)!=b:return []
    c=b.fork(dict(b.plan,events=inputs((7,0))))
    if c.run(500,pause=161)!=c:return []
    for e in c.enemies.values():diagonal(e)
    c.shadow=c.shadow-c.units['イネス']['area']
    c.cfg=dict(c.cfg,coin_radius=4,coin_projectile=.4)
    if c.run(500,pause=174)!=c:return []
    out=[]
    for trago in (174.3,175,176,177,178):
        q=sorted([dict(e,t=trago) if e['t']==174.3 else e for e in pair((7,2),202.5)],key=lambda e:e['t'])
        h=c.fork(dict(c.plan,events=q))
        if h.run(500,pause=192)!=h:continue
        for m in (194,196,198,200,202.5):
            z=sorted([dict(e,t=m) if e['t']==202.5 else e for e in q],key=lambda e:e['t'])
            d=h.fork(dict(h.plan,events=z))
            d.run(500,pause=240)
            out.append([seed,(trago,m),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                   [(round(e['t'],3),e['id'],e['target']) for e in d.log if e['event']=='coin' and e['t']>178],d.kills])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3116,3140)),[])
    (HERE/'cage103.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (230,225,220,215,210)],sum(sum(i==41 and n.startswith('ドローン') for t,i,n in x[4])>=2 for x in g),k,len(g),Counter(x[3] for x in g).most_common(2)))
    for row in sorted(scores,reverse=True)[:10]:print(row)
