"""A113 diagnostic. Censor upper stone contact, not the actual placement."""
from approach114 import *
def batch(seed):
    b=open_run(113,seed,True)
    if not b or b.errors or b.leaks or b.run(500,pause=159.5)!=b:return []
    out=[]
    for delta in (0,.2,.4,.5,.6):
        d=b.fork(b.plan);project(d,delta)
        if d.run(500,pause=161)!=d:continue
        for e in d.enemies.values():diagonal(e)
        d.shadow=d.shadow-d.units['イネス']['area']
        if d.run(500,pause=167.3)!=d:continue
        if not all(x['ok'] for x in d.checks if x['t']>=159) or (3,2) not in d.stones:continue
        for until in (0,172.2):
            c=d.fork(d.plan)
            if until:c.ready_at[3,2]=until
            c.run(500,pause=175)
            rocks=[(x['t'],x['pos']) for x in c.log if x['event']=='stone' and 159<x['t']<171.8]
            if any(p==(3,3) for t,p in rocks):continue
            out.append([seed,(delta,until),round(c.t,3),c.leaks[0]['id'] if c.leaks else 'ok',c.kills,rocks])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3180,3204)),[])
    (HERE/'contact114.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for a in sorted(set(r[1] for r in data)):
        g=[x for x in data if x[1]==a]
        print(a,len(g),sum(abs(x[2]-171.8)<.6 for x in g),min(g,key=lambda r:abs(r[2]-171.8)))
