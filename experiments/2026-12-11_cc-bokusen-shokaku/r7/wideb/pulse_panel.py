"""Align the slow pulse with the fish crossing the bottom edge of the drone."""
from timing_panel import *
def chart2(spec):
    mag,dr,shift,last=spec
    p=chart((178,185,189.2,mag))
    times={t:round(t-shift,3) for t in (225.5,229.6,233.7)}
    times[237.8]=last
    a=[dict(e,pos=list(dr)) if e['t']==218.25 else dict(e,pos=[7,1]) if e['t']==236.4 else dict(e,t=times.get(e['t'],e['t'])) for e in p['events']]
    return dict(p,events=a)
def batch(job):
    seed,mag=job
    b=WaitStone(dict(chart2((mag,(7,2),0,237.8)),seed=seed));b.interval_f=9
    if b.run(500,pause=218)!=b:return []
    rows=[]
    for dr in [(7,2),(7,3)]:
        a=b.fork(dict(chart2((mag,dr,0,237.8)),seed=seed))
        if a.run(500,pause=224)!=a:continue
        for shift in [0,.2,.4,.5,.6]:
            for last in [237.75-shift,237.8,237.9]:
                spec=mag,dr,shift,last
                c=a.fork(dict(chart2(spec),seed=seed))
                r=c.run(500)
                rows.append((spec,round(c.t,2),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    seeds=[463,468,474]
    jobs=list(product(seeds,[201.2,201.4,201.5,201.6,202.9]))
    with ProcessPoolExecutor(10) as pool:
        data={str(k):v for k,v in zip(jobs,pool.map(batch,jobs))}
    for s,rs in data.items():print(s,sorted(rs,key=lambda r:-r[1])[:1])
    (HERE/'pulse_panel.json').write_text(json.dumps(data),'utf8')
