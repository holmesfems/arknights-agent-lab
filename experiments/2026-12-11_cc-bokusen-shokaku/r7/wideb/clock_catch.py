"""How much can moving both Trago casts forward help on each ordering?"""
from clock_panel import *
from frame_burst import battle
from itertools import product
GRID=list(product([5316,5322,5325,5328,5331,5334],[184,185,187]))
def earlier(tr,man):
    p=battle(15,30,tr,man)
    a=[dict(e,t=round((tr+2102)/30,7)) if e['t']==248.0666667 else e for e in p['events']]
    return dict(p,events=a)
def batch(job):
    s,aligned=job
    cls=Clock if aligned else Model
    b=cls(dict(bind(15,30),seed=s))
    assert b.run(500,pause=177)==b
    rows=[]
    for spec in GRID:
        c=b.fork(dict(earlier(*spec),seed=s))
        r=c.run(500)
        rows.append([round(c.t,3),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']])
    return rows
if __name__=='__main__':
    jobs=list(product([1184,1186,1187,1191,1193,1194,1197,1198,1201,1203],[False,True]))
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,jobs))
    (HERE/'clock_catch.json').write_text(json.dumps(list(zip(jobs,rows))),'utf8')
    for aligned in (0,1):
        data=rows[aligned::2]
        print(aligned,sorted([(sum(x[0]>=260 for x in rs),sum(x[0]>=280 for x in rs),spec) for spec,rs in zip(GRID,zip(*data))],reverse=True)[:3],max((r for rs in data for r in rs),key=lambda x:x[0]))
