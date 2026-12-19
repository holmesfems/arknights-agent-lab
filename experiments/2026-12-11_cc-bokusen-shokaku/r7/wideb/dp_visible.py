"""Use displayed integer DP at 118 s, then retry the pair of stones when available."""
from dp_delay import *
from wait_stone import WaitStone
def visible(job):
    s,m=job
    p=start(delay(3180,0),s,m).plan
    b=WaitStone(p)
    b.interval_f=9
    assert b.run(500,pause=118)==b
    dt=60 if b.dp>=1 else 0
    c=b.fork(dict(p,events=delay(3180,dt)['events']))
    c.run(500)
    fixed=dict(p,events=c.accepted+[x['action'] for x in c.errors[:1]])
    r=Model(fixed)
    result=r.run(500)
    assert (r.t,r.kills,r.leaks,r.errors)==(c.t,c.kills,c.leaks,c.errors)
    return (s,m,b.dp,dt,r.t,r.kills,result['outcome'],r.errors[0]['reason'] if r.errors else r.leaks[0]['id'] if r.leaks else None)
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        rows=list(pool.map(visible,[(s,m) for s in (729,1266,1201,1298) for m in ('start','launch')]))
    print(rows)
    (HERE/'dp_visible.json').write_text(json.dumps(rows,indent=2),'utf8')
