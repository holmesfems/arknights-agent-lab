"""Move coin carrier 41 through the portal before Magallan's recall."""
from pulse_panel import chart2
from horizontal import *
def portal(delta,q,mag,shift):
    p=chart2((mag,(7,2),shift,237.75-shift))
    a=[dict(e,t=round(e['t']-delta,3),pos=list(q) if e['t']==204.18 else e['pos']) if 192<=e['t']<=204.18 and e.get('value')=='Stone' else e for e in p['events']]
    return dict(p,events=sorted(a,key=lambda e:e['t']))
def batch(job):
    s,d=job
    b=start(s,187)
    out=[]
    for q,mag in product([(9,5),(9,4),(9,3)], [201.25,201.5,201.7,201.9]):
        c=b.fork(dict(portal(d,q,mag,.4),seed=s))
        if c.run(500,pause=224)!=c or 'マントラ' not in c.units:
            out.append(((d,q,mag,None),(round(c.t,2),c.kills,'prefix')))
            continue
        for shift in (0,.2,.4,.5):
            spec=d,q,mag,shift
            out.append((spec,result(c.fork(dict(portal(*spec),seed=s)))))
    return out
if __name__=='__main__':
    jobs=list(product([463,474],[0,.5,1,1.25,1.5,1.75,2,2.5,3,4]))
    with ProcessPoolExecutor(9) as pool:
        rows=list(pool.map(batch,jobs))
    (HERE/'portal_phase.json').write_text(json.dumps(rows),'utf8')
    for job,rs in zip(jobs,rows):print(job,max(rs,key=lambda x:x[1][0]))
