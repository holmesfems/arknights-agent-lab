"""Exploit all three glyphs occupied so that entry order becomes consistent."""
from wide_fish_phase import early
from horizontal import *
def schedule(t,tr,m,mag,stone):
    p=early(94.5,t)
    times={178:tr,185:m,202.5:mag,308.3:312}
    a=[dict(e,pos=list(stone)) if e['t']==212.3 else dict(e,t=times.get(e['t'],e['t'])) for e in p['events']]
    return dict(p,events=sorted(a,key=lambda e:e['t']))
def batch(job):
    s,t=job
    b=WaitStone(dict(early(94.5,t),seed=s));b.interval_f=9
    if b.run(500,pause=175)!=b:return []
    rows=[]
    for tr,m in product([177.5,178],[184,185,187]):
        a=b.fork(dict(schedule(t,tr,m,203,(7,0)),seed=s))
        if a.run(500,pause=197)!=a:continue
        for mag in [198.4,201.5,202.5,203,203.15]:
            c=a.fork(dict(schedule(t,tr,m,mag,(7,0)),seed=s))
            if c.run(500,pause=212)!=c:continue
            for stone in [(7,0),(8,0),(9,0)]:
                spec=t,tr,m,mag,stone
                rows.append([spec,result(c.fork(dict(schedule(*spec),seed=s)),282)])
    return rows
if __name__=='__main__':
    jobs=list(product([463,459,468],[104.75,105,106.5,107.5]))
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,jobs))
    (HERE/'three_fish.json').write_text(json.dumps(rows),'utf8')
    for job,rs in zip(jobs,rows):
        print(job,max(rs,key=lambda r:r[-1][0],default=None),Counter(r[-1][-1] for r in rs).most_common(3))
