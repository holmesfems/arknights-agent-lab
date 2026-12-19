"""A115 with Fortune shifted to 109.7 for every seed."""
from approach114 import *
def opening(seed,k=115):
    q=sorted([dict(e,t=109.7) if e['t']==106.38 else e for e in recorded(k)],key=lambda e:e['t'])
    b=WaitStone(start(dict(T,events=q),seed,'launch').plan);b.interval_f=9;b.shape='tile'
    if b.run(500,pause=104.811)!=b:return []
    b.dp=16;b.rec.phase=461
    if b.run(500,pause=139)!=b:return []
    b=branch(b,21,False)
    if b.run(500,pause=147)!=b:return []
    b=trial(b,q[41]['t'],q[42]['t'],3.97,.6,0,.18,1.07,resume=True,return_failure=True)
    if not b or b.errors or b.leaks or b.run(500,pause=159.5)!=b:return []
    return b

def batch(seed):
    b=opening(seed)
    if not b:return []
    out=[]
    for delta in (0,.2,.4):
        d=b.fork(b.plan);project(d,delta)
        if d.run(500,pause=161)!=d:continue
        for e in d.enemies.values():diagonal(e)
        d.shadow=d.shadow-d.units['イネス']['area']
        if d.run(500,pause=173.5)!=d:continue
        if any(not x['ok'] for x in d.checks if x['t']>159):continue
        rocks=[x['pos'] for x in d.log if x['event']=='stone' and 165<x['t']<173.5]
        if (3,2) not in rocks or (3,3) in rocks:continue
        for t in (173.59,173.69,173.8,173.9,174,174.25):
            q=[dict(e,t=t) if e['t']==173.59 else e for e in d.plan['events']]
            h=d.fork(dict(d.plan,events=q))
            h.cfg=dict(h.cfg,coin_radius=3.97,coin_projectile=.18)
            h.run(500,pause=225)
            out.append([seed,(delta,t),round(h.t,3),h.errors[0]['reason'] if h.errors else h.leaks[0]['id'] if h.leaks else 'ok',h.kills,
                [(round(e['t'],3),e['id'],e.get('pos')) for e in h.log if e['event']=='burst' and 173<e['t']<181],
                [e for e in h.deaths if 173<e['t']<181]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3180,3276)),[])
    (HERE/'delay116.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for a in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==a]
        print(a,len(g),sum(abs(x[2]-180.3)<.8 for x in g),sum(x[2]>185 for x in g),sum(x[2]>210 for x in g),Counter(x[3] for x in g).most_common(3))
    print(sorted([r for r in data if r[1][1]==173.59],key=lambda x:abs(x[2]-180.3))[:2])
