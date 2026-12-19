"""Keep the mountain intact by catching fish 49 with the second linked pair."""
from three_fish import schedule
from horizontal import *
def route(t,mag,shift,q,z):
    p=schedule(t,178,185,mag,z)
    a=[dict(e,pos=list(q),t=round(e['t']+shift,3)) if e['t']==208.24 else
       dict(e,t=round(e['t']+shift,3)) if e['t'] in (212.3,216.36,220.42) else e for e in p['events']]
    return dict(p,events=sorted(a,key=lambda e:e['t']))
def batch(job):
    s,t,mag=job
    b=WaitStone(dict(schedule(t,178,185,mag,(7,0)),seed=s));b.interval_f=9
    if b.run(500,pause=208)!=b:return []
    rows=[]
    for shift,q,z in product([0,.2,.4,.6,.8,.95],[(8,0),(7,0),(7,1)],[(7,0),(7,1),(8,0),(8,1),(6,0)]):
        spec=t,mag,shift,q,z
        c=b.fork(dict(route(*spec),seed=s))
        rows.append((spec,result(c,270)))
    return rows
if __name__=='__main__':
    jobs=list(product([463,459],[105,107.5],[202.5,203]))
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(batch,jobs))
    (HERE/'top_lane.json').write_text(json.dumps(rows),'utf8')
    for job,rs in zip(jobs,rows):print(job,max(rs,key=lambda x:x[1][0],default=None))
