"""Two stamp-safe drones. Look for both launches by #41 before teleport."""
from stamp101 import *

def begin(seed,mode='single'):
    a=chart100()
    b=replay82(sorted(a,key=lambda e:e['t']),seed)
    b.shape='tile'
    if b.run(500,pause=158)!=b:return
    c=b.fork(dict(b.plan,events=inputs((7,0))))
    if c.run(500,pause=161)!=c:return
    if mode=='single':
        for e in c.enemies.values():diagonal(e)
        c.shadow=c.shadow-c.units['イネス']['area']
    c.cfg=dict(c.cfg,coin_radius=4,coin_projectile=.4)
    if c.run(500,pause=179)==c:return c

def pair(pos,mag):
    a=inputs((7,0))
    return sorted([dict(e,pos=list(pos)) if e['t']==180.7 else dict(e,t=mag) if e['t']==182.9 else e for e in a],key=lambda e:e['t'])

def batch(seed):
    c=begin(seed)
    if c is None:return []
    out=[]
    for pos in [(6,1),(7,1),(7,2),(8,2)]:
        for mag in (182.9,192.6,195,197.5,199,202.5):
            q=pair(pos,mag)
            d=c.fork(dict(c.plan,events=q))
            d.run(500,pause=240)
            out.append([seed,(pos,mag),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                        [(round(e['t'],3),e['id'],e['target']) for e in d.log if e['event']=='coin' and e['t']>178],d.kills])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3116,3132)),[])
    (HERE/'two102.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (230,220,215,210,200)],sum(sum(i==41 and n.startswith('ドローン') for t,i,n in x[4])>=2 for x in g),k,Counter(x[3] for x in g).most_common(2)))
    for row in sorted(scores,reverse=True)[:10]:print(row)
