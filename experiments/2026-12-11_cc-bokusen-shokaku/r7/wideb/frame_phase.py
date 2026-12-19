"""Find a second cage frame that steers fish 19 onto the lower glyph."""
from frame_panel import *
from observe import observe
def plan(f):
    a=[dict(e,t=round(104+f/30,7)) if e['t']==104 else e for e in P['events']]
    return dict(P,events=a)
def batch(s):
    b=Model(dict(P,seed=s))
    assert b.run(500,pause=103.8)==b
    rows=[]
    for f in FRAMES:
        c=b.fork(dict(plan(f),seed=s))
        obs=None
        if c.run(500,pause=181)==c:
            obs=observe(c)['fish']
            if obs=='110':c.run(500,pause=265)
        rows.append([obs,round(c.t,2),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else None])
    return rows
FRAMES=list(range(-2,17))
if __name__=='__main__':
    seeds=range(1184,1204)
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,seeds))
    (HERE/'frame_phase.json').write_text(json.dumps(rows),'utf8')
    for f,rs in zip(FRAMES,zip(*rows)):print(f,Counter(r[0] for r in rs),sum(x[1]>260 for x in rs),flush=True)
