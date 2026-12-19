"""Advance the third and fourth cages together to catch the new leading fish."""
from frame_join import *
def catch(m,tr,man=185):
    p=joint(15,m,23)
    times={178:round(tr/30,7),248.0666667:round((tr+2102)/30,7),185:man}
    assert any(e['t']==248.0666667 for e in p['events'])
    return dict(p,events=sorted([dict(e,t=times.get(e['t'],e['t'])) for e in p['events']],key=lambda e:e['t']))
def batch(job):
    s,m=job
    b=Model(dict(joint(15,m,23),seed=s))
    if b.run(500,pause=176)!=b:return []
    rows=[]
    for tr,man in product([5280,5304,5316,5322,5328,5331,5334,5336],[184,185,187]):
        c=b.fork(dict(catch(m,tr,man),seed=s))
        r=c.run(500)
        rows.append((tr,man,round(c.t,3),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    jobs=list(product([1184,1186,1187,1191,1193],[4308,4323]))
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,jobs))
    (HERE/'frame_catch.json').write_text(json.dumps(list(zip(jobs,rows))),'utf8')
    for j,rs in zip(jobs,rows):print(j,max(rs,key=lambda x:x[2],default=None),Counter(x[-1] for x in rs).most_common(3))
