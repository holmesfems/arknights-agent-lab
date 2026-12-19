"""Capture the shot at 24.667 s by delaying the first S2. Keep the recorded 3.1s swap."""
from dp_open import *
def extend(i,j,s,dt=0):
    p=plan(j,2564,2614,s)
    times={12.4:i,46.4:i+1020,48:max(1440,i+1065)}
    return dict(p,events=[dict(e,t=round((times.get(e['t'],round(e['t']*30))+(dt if 118<=e['t']<130 else 0))/30,7)) for e in p['events']])
def batch(i):
    b=start(extend(i,2460,3255),729,'launch')
    if b.run(500,pause=80)!=b:return []
    rows=[]
    for j in range(max(i+2040,2400),2455,6):
        c=b.fork(dict(extend(i,j,3255),seed=729,model=b.plan['model']))
        if c.run(500,pause=105)!=c:continue
        for s in range(3165,3301,12):
            d=c.fork(dict(extend(i,j,s),seed=729,model=b.plan['model']))
            d.run(500,pause=181)
            rows.append((i,j,s,d.t,d.dp,d.rec.phase))
            if d.t>180:break
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        rows=sum(pool.map(batch,range(381,415,3)),[])
    (HERE/'dp_extend.json').write_text(json.dumps(rows),'utf8')
    print(len(rows),Counter(r[3] for r in rows),sorted(rows,key=lambda r:-r[3])[:6])
