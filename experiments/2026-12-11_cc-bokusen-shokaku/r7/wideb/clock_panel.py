"""Pair both clocks on frame-based charts, keeping the same RNG and all inputs."""
from fish_clock import Clock,Model,HERE,json,ProcessPoolExecutor
from frame_bind import bind
from frame_panel import P
from collections import Counter

def test(job):
    s,variant=job
    plan=dict(bind(15,30) if variant else P,seed=s)
    rows=[]
    for cls in (Model,Clock):
        b=cls(plan)
        r=b.run(500)
        if b.kills==57:
            c=cls(dict(plan,events=plan['events'][:b.done]))
            assert c.run(500)['outcome']=='VICTORY' and c.t==b.t
        rows.append([round(b.t,4),b.kills,b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else r['outcome']])
    return rows
if __name__=='__main__':
    jobs=[(s,v) for v in (0,1) for s in range(1184,1204)]
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(test,jobs))
    (HERE/'clock_panel.json').write_text(json.dumps(list(zip(jobs,rows))),'utf8')
    for group in (rows[:20],rows[20:]):
        print(sum(a!=b for a,b in group))
        for rs in zip(*group):print(Counter(r[-1] for r in rs),[sum(r[0]>=t for r in rs) for t in (220,240,260,280,300)])
