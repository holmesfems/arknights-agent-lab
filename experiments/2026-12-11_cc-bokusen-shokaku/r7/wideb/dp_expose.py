"""Move both drones forward so the second is targetable before the 201s volley."""
from dp_aim import *
def early(mag,dr,man=5610,skill=6060,shift=-6):
    a=plan2(man,skill,shift,5676)
    return sorted([dict(e,t=round(mag/30,7)) if e['t']==145 else dict(e,t=round(dr/30,7)) if i==45 else dict(e,t=round((dr+541)/30,7)) if i==49 else e for i,e in enumerate(a)],key=lambda e:e['t'])
def probe(mag):
    b=setup(1762,103)
    c=b.fork(dict(b.plan,events=early(mag,4720)))
    if c.run(500,pause=155)!=c:return []
    rows=[]
    for dr in range(max(mag+451,4690),4728,4):
        for man in [5540,5610,5630]:
            d=c.fork(dict(c.plan,events=early(mag,dr,man)))
            r=outcome(d)
            rows.append((mag,dr,man,*r,[x['name'] for x in d.log if x['event']=='death' and x['t']>175 and x['name'] in ('マントラ','トラゴーディア')]))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=sum(pool.map(probe,range(4170,4275,9)),[])
    (HERE/'dp_expose.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    print(Counter(r[4] for r in rows),sorted(rows,key=lambda r:-r[3])[:4],len([r for r in rows if r[3]>225 and not r[-1]]))
