"""Test reversing the order of the two decoys to change fish arrival."""
from timing_panel import *
def chart(route):
    dr,dr2,t,stone=route
    actions=[dict(e,pos=list(dr)) if e['t']==218.25 else dict(e,pos=list(dr2)) if e['t']==236.4
             else dict(e,t=t,pos=list(stone)) if e['t']==229.6 else dict(e,t=224.55) if e['t']==225.5 else e for e in P['events']]
    return dict(P,events=sorted(actions,key=lambda e:e['t']))
def batch(seed):
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    if b.run(500,pause=218.22)!=b:return []
    rows=[]
    for dr in [(7,1),(7,2),(7,3),(6,2),(6,3),(8,2),(8,3),(5,3),(4,3)]:
        dr2=(7,2) if dr==(7,1) else (7,1)
        a=b.fork(dict(chart((dr,dr2,229.6,(3,0))),seed=seed))
        if a.run(500,pause=228.55)!=a: continue
        for t,stone in product([228.65,229.6],[(3,0),(3,1),(3,2)]):
            spec=dr,dr2,t,stone
            c=a.fork(dict(chart(spec),seed=seed))
            r=c.run(500)
            rows.append((spec,round(c.t,2),c.kills,len(c.units.keys() & c.load.keys()),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    seeds=[463,468,469,474,478,479,459,465,136]
    with ProcessPoolExecutor(9) as pool:
        data=dict(zip(seeds,pool.map(batch,seeds)))
    for s,rs in data.items():print(s,sorted(rs,key=lambda r:-r[1])[:2])
    (HERE/'route_panel.json').write_text(json.dumps(data),'utf8')
