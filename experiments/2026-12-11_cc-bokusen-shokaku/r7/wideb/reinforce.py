"""Compare extra slow and drone placement while the fourth cage is active."""
from timing_panel import *
def chart(spec):
    dr,mag,stone=spec
    a=[dict(e,t=mag) if e['t']==249 else dict(e,pos=list(dr)) if e['t']==255 else e for e in P['events'] if e['t']!=255 or dr]
    if stone:
        t,q=stone
        a.append(dict(t=t,pos=list(q),op='device',cost=2,value='Stone'))
    return dict(P,events=sorted(a,key=lambda e:e['t']))
def batch(seed):
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    assert b.run(500,pause=245.95)==b
    rows=[]
    for dr in [(3,1),(5,0),()]:
        for mag in [249,251,254,258]:
            for stone in [(),(246,(3,0)),(251,(3,1)),(268.3,(3,1)),(269,(3,2))]:
                spec=dr,mag,stone
                c=b.fork(dict(chart(spec),seed=seed))
                r=c.run(500)
                rows.append((spec,round(c.t,2),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    seeds=[459,465,467,473,481,485,488,490,136]
    with ProcessPoolExecutor(9) as pool:
        data=dict(zip(seeds,pool.map(batch,seeds)))
    for s,rs in data.items():print(s,sorted(rs,key=lambda r:-r[1])[:1])
    (HERE/'reinforce.json').write_text(json.dumps(data),'utf8')
