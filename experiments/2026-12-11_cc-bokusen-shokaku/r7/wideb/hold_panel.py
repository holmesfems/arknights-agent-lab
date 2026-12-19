"""Move the stone sequence left to catch the lead fish in the inner cage."""
from timing_panel import *
def chart(spec):
    shift,last,tr=spec
    times={t:round(t-shift,3) for t in [225.5,229.6,233.7]}
    times.update({237.8:last,248.06:tr})
    return dict(P,events=[dict(e,t=times.get(e['t'],e['t'])) for e in P['events']])
def batch(seed):
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    assert b.run(500,pause=224)==b
    rows=[]
    for shift in [0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1]:
        a=b.fork(dict(chart((shift,237.8,248.06)),seed=seed))
        if a.run(500,pause=236.6)!=a:continue
        for last in sorted(set([237.75-shift,237.8,237.9])):
            spec=shift,last,248.06
            c=a.fork(dict(chart(spec),seed=seed))
            c.run(500,pause=248.2)
            q=c.enemies.get(37,{}).get('block')
            if c.cut:r=c.run(500)
            rows.append((spec,round(c.t,2),c.kills,q,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    seeds=[459,465,467,473,481,485,488,490,136]
    with ProcessPoolExecutor(9) as pool:
        data=dict(zip(seeds,pool.map(batch,seeds)))
    for s,rs in data.items():print(s,sorted(rs,key=lambda r:-r[1])[:1],Counter(r[3] for r in rs))
    (HERE/'hold_panel.json').write_text(json.dumps(data),'utf8')
