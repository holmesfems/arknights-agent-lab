"""Scan the first two Magallan phases together to change the dive sequence."""
from frame_bind import *
def joint(f,m1,m2=30):
    p=bind(f,m2)
    a=[dict(e,t=round(m1/30,7)) if e['t']==145 else e for e in p['events']]
    return dict(p,events=sorted(a,key=lambda x:x['t']))
def batch(job):
    s,f,lo=job
    b=Model(dict(plan(f),seed=s));assert b.run(500,pause=138)==b
    rows=[]
    for m in range(lo,lo+45,3):
        c=b.fork(dict(joint(f,m),seed=s))
        if c.run(500,pause=198)!=c:continue
        for m2 in (23,30):
            d=c.fork(dict(joint(f,m,m2),seed=s))
            d.run(500,pause=266)
            rows.append((m,m2,round(d.t,3),d.kills,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'))
    return rows
if __name__=='__main__':
    jobs=list(product([1184,1186,1187,1191],[15],range(4140,4365,45)))
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,jobs))
    (HERE/'frame_join.json').write_text(json.dumps(list(zip(jobs,rows))),'utf8')
    for j,rs in zip(jobs,rows):
        if rs:print(j,max(rs,key=lambda x:x[2]),Counter(x[-1] for x in rs).most_common(3))
