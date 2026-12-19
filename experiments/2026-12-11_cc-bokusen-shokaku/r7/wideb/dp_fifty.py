"""Delay fish 50 until (4,3) is free, while preserving the right lane."""
from dp_middle import *
from itertools import product
def route(x,y,z):
    return [dict(e,pos=list({61:x,63:y,64:z}[i])) if i in (61,63,64) else e for i,e in enumerate(chart(5550,6075))]
def sweep(x):
    b=setup(1761,216)
    out=[]
    for y in [(9,5),(9,4),(8,0),(7,0),(6,2),(4,3),(4,2),(3,2),(3,1),(3,0),(7,3)]:
        c=b.fork(dict(b.plan,events=route(x,y,(9,4))))
        if c.run(500,pause=225.4)!=c:continue
        e=c.enemies[50]
        for z in [(9,4),(9,5),(9,3),(3,0),(3,1),(4,3)]:
            d=c.fork(dict(c.plan,events=route(x,y,z)))
            out.append((x,y,z,e['hidden'],e['pos'],*outcome(d)))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        rows=sum(pool.map(sweep,[(4,3),(4,2),(6,2),(3,2),(7,3),(7,2),(9,5),(9,4)]),[])
    (HERE/'dp_fifty.json').write_text(json.dumps(rows),'utf8')
    print(len(rows),sum(r[3] for r in rows),Counter(r[-1] for r in rows),sorted(rows,key=lambda r:-r[-2])[:3])
