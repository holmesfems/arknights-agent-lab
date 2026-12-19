"""Bring Magallan forward and cover the cage exit with Bagpipe."""
from reinforce import chart as base, WaitStone, HERE, json, ProcessPoolExecutor, product, Counter

def chart(spec):
    mag,ret,bag,pos=spec
    p=base(((5,0),mag,()))
    times={295.5:ret,295.7:ret+.2,296:max(mag+45.15,ret+.45),294.3:bag}
    a=[dict(e,t=bag,pos=list(pos)) if e['t']==294.3 else dict(e,t=times.get(e['t'],e['t'])) for e in p['events']]
    return dict(p,events=sorted(a,key=lambda e:e['t']))

def batch(seed):
    b=WaitStone(dict(base(((5,0),249,())),seed=seed));b.interval_f=9
    assert b.run(500,pause=248.1)==b
    rows=[]
    for mag in [248.15,249,250]:
        a=b.fork(dict(chart((mag,295.5,294.3,(3,0))),seed=seed))
        if a.run(500,pause=290)!=a:continue
        for ret,bag,pos in product([291.5,292.5,293.5,294.5,295.5],[293.2,294.3,295.3],[(3,0),(4,0)]):
            spec=mag,ret,bag,pos
            c=a.fork(dict(chart(spec),seed=seed))
            r=c.run(500)
            rows.append((spec,round(c.t,2),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    seeds=[459,465,467,473,481,485,488,490,136]
    with ProcessPoolExecutor(9) as pool:
        data=dict(zip(seeds,pool.map(batch,seeds)))
    for s,rs in data.items():print(s,sorted(rs,key=lambda r:-r[1])[:1],Counter(r[-1] for r in rs).most_common(3))
    (HERE/'escape_panel.json').write_text(json.dumps(data),'utf8')
