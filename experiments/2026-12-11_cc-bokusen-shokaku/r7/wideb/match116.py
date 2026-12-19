from delay116 import *
def batch(seed):
    b=opening(seed,116)
    if not b:return []
    out=[]
    for delta in (0,.1,.2,.3,.4):
        d=b.fork(b.plan);project(d,delta)
        if d.run(500,pause=161)!=d:continue
        for e in d.enemies.values():diagonal(e)
        d.shadow=d.shadow-d.units['イネス']['area']
        if d.run(500,pause=173.5)!=d:continue
        if any(not x['ok'] for x in d.checks if x['t']>159):continue
        rocks=[x['pos'] for x in d.log if x['event']=='stone' and 165<x['t']<173.5]
        if (3,2) not in rocks or (3,3) in rocks:continue
        for t in (173.59,173.69,173.8):
            q=[dict(e,t=t) if e['t']==173.59 else e for e in d.plan['events']]
            h=d.fork(dict(d.plan,events=q))
            h.cfg=dict(h.cfg,coin_radius=3.97,coin_projectile=.18)
            h.run(500,pause=211)
            out.append([seed,(delta,t),round(h.t,3),h.errors[0]['reason'] if h.errors else h.leaks[0]['id'] if h.leaks else 'ok',h.kills])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3180,3228)),[])
    (HERE/'match116.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for a in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==a]
        print(a,len(g),sum(abs(x[2]-176.4)<.6 for x in g),sum(x[2]>185 for x in g),sum(x[2]>210 for x in g),min(g,key=lambda x:abs(x[2]-176.4)))
