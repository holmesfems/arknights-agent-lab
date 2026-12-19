"""Test if cage 3 can free the contested lower glyph before #50 touches it."""
from frame_bind import *
def battle(f,mag,tr,man=185):
    p=bind(f,mag)
    a=[dict(e,t=round(tr/30,7)) if e['t']==178 else dict(e,t=man) if e['t']==185 else e for e in p['events']]
    return dict(p,events=sorted(a,key=lambda e:e['t']))
def batch(job):
    s,f=job
    b=Model(dict(plan(f),seed=s));assert b.run(500,pause=175)==b
    rows=[]
    for tr,man in product(range(175*30,178*30+1,6),[184,185,187]):
        c=b.fork(dict(battle(f,30,tr,man),seed=s))
        c.run(500,pause=266)
        ts=[a['t'] for a in c.stage.events if a.get('id')==18 and a['op']=='surface' and a['t']>207]
        rows.append((tr,man,ts,round(c.t,3),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'))
    return rows
if __name__=='__main__':
    jobs=list(product([1184,1186,1187,1191,1193],[14,15]))
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,jobs))
    (HERE/'frame_burst.json').write_text(json.dumps(rows),'utf8')
    for j,rs in zip(jobs,rows):print(j,max(rs,key=lambda r:r[3]),Counter(tuple(r[2][:1]) for r in rs).most_common(4))
