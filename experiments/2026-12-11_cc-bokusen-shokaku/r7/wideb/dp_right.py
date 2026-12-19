"""Keep the double slow and restore the missing right-hand stone."""
from dp_fifty import *
def change(a,edits):
    return [dict(e,pos=list(edits[i])) if i in edits else e for i,e in enumerate(a)]
def test(job):
    index,z=job
    b=setup(1761,211)
    rows=[]
    for w in [(9,5),(9,4),(9,3),(7,0)]:
        a=change(route((4,3),(9,5),z),{60:w})
        if index==60:a=change(a,{60:(4,3),61:w})
        c=b.fork(dict(b.plan,events=a))
        if c.run(500,pause=229.58)!=c:continue
        for v in [(9,4),(9,5),(9,3),(9,2),(4,3),(3,2),(3,1),(8,0)]:
            d=c.fork(dict(c.plan,events=change(a,{66:v})))
            rows.append((index,z,w,v,c.enemies[50]['hidden'],*outcome(d)))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        rows=sum(pool.map(test,product([60,61],[(9,5),(9,4),(9,3),(9,2)])),[])
    (HERE/'dp_right.json').write_text(json.dumps(rows),'utf8')
    print(len(rows),Counter(r[-1] for r in rows),sorted(rows,key=lambda r:-r[-2])[:4])
