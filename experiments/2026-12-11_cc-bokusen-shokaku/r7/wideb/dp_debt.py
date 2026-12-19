"""Adjust debt duration before the second Knife and preserve the original stone times."""
from dp_extend import *
def tune(i,j,k,back):
    p=extend(i,j,3249)
    times={25:k,26:k+31,30:3280,31:3280+back,32:3284+back}
    return dict(p,events=[dict(e,t=round(times[n]/30,7)) if n in times else e for n,e in enumerate(p['events'])])
def sweep(i):
    b=start(tune(i,2460,2614,2),729,'launch')
    if b.run(500,pause=80)!=b:return []
    rows=[]
    for j in range(i+2040,2452,5):
        c=b.fork(dict(tune(i,j,2614,2),seed=729,model=b.plan['model']))
        if c.run(500,pause=86)!=c:continue
        for k in range(2601,2665,4):
            d=c.fork(dict(tune(i,j,k,2),seed=729,model=b.plan['model']))
            if d.run(500,pause=114)!=d:continue
            dp,phase=d.dp,d.rec.phase
            if dp>=2 or dp==1 and phase>=680:d.run(500,pause=181)
            rows.append((i,j,k,dp,phase,d.t))
            if d.t>180:break
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        rows=sum(pool.map(sweep,range(381,412,3)),[])
    (HERE/'dp_debt.json').write_text(json.dumps(rows),'utf8')
    print(len(rows),Counter(r[5] for r in rows),sorted(rows,key=lambda r:-(r[3]*800+r[4]))[:5])
