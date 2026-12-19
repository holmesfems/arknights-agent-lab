"""Retune the preceding bind to keep fish 37 in the water through the stamp."""
from frame_phase import *
from itertools import product
def swim(f,mag,dr=(3,1)):
    p=plan(f)
    a=[dict(e,t=round(mag/30,7)) if e['t']==145 else dict(e,pos=list(dr)) if e['t']==160.5 else e for e in p['events']]
    return dict(p,events=sorted(a,key=lambda e:e['t']))
def batch(job):
    s,f=job
    b=Model(dict(plan(f),seed=s));assert b.run(500,pause=130)==b
    out=[]
    for mag in range(130*30,145*30+16,10):
        c=b.fork(dict(swim(f,mag),seed=s))
        obs=None
        if c.run(500,pause=181)==c:
            obs=observe(c)['fish']
            c.run(500,pause=266)
        out.append((mag,obs,round(c.t,3),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'))
    return out
if __name__=='__main__':
    jobs=list(product([1184,1186,1187,1191,1193],[14,15]))
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,jobs))
    (HERE/'frame_swim.json').write_text(json.dumps(rows),'utf8')
    for job,rs in zip(jobs,rows):print(job,max(rs,key=lambda r:r[2]),Counter(x[-1] for x in rs).most_common(5))
