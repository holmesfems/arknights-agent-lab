"""Bind the surfacing fish at (3,3) until (3,2) clears on the next swim tick."""
from frame_phase import *
from itertools import product
def bind(f=15,mag=24,dr=(4,2)):
    p=plan(f)
    a=[dict(e,t=round(202+mag/30,7)) if e['t']==202.5 else dict(e,pos=list(dr)) if e['t']==198 else e for e in p['events']]
    return dict(p,events=a)
GRID=list(product((14,15),(23,25,28,30,33,36),((4,2),(3,2))))
def batch(s):
    rows=[]
    for f in [14,15]:
        b=Model(dict(plan(f),seed=s))
        if b.run(500,pause=198)!=b:
            rows.extend([(round(b.t,2),b.kills,'prefix')]*12)
            continue
        for spec in GRID:
            if spec[0]!=f:continue
            c=b.fork(dict(bind(*spec),seed=s))
            r=c.run(500)
            rows.append((round(c.t,2),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,range(1184,1204)))
    (HERE/'frame_bind.json').write_text(json.dumps(rows),'utf8')
    for spec,rs in zip(GRID,zip(*rows)):print(spec,[sum(r[0]>=t for r in rs) for t in (220,240,260,280,300)],max(r[0] for r in rs),Counter(x[-1] for x in rs).most_common(3))
