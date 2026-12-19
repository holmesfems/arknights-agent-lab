"""Locate bait outside the writers' opening volley."""
from dp_expose import *
def test(pos):
    b=setup(1762,103)
    c=b.fork(dict(b.plan,events=early(4233,4690,5540)))
    if c.run(500,pause=140)!=c:return []
    rows=[]
    for mag,dr in [(4233,4690),(4233,4706),(4269,4720)]:
        d=c.fork(dict(c.plan,events=early(mag,dr,5540)))
        if d.run(500,pause=173)!=d:continue
        for man in (5540,5610,5630):
            a=[dict(e,pos=list(pos)) if e.get('value')=='Drone' and 173<e['t']<178 else e for e in early(mag,dr,man)]
            e=d.fork(dict(d.plan,events=a))
            r=outcome(e)
            rows.append((pos,mag,dr,man,*r,[x['name'] for x in e.log if x['event']=='death' and x['t']>175 and x['name'] in ('マントラ','トラゴーディア')],[(x['t'],x['target']) for x in e.log if x['event']=='coin' and x['id']==40]))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=sum(pool.map(test,[(x,y) for x in range(6,10) for y in range(5)]),[])
    (HERE/'dp_range.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    print(Counter(r[5] for r in rows),sorted(rows,key=lambda r:-r[4])[:3],len([r for r in rows if r[4]>225 and not r[6]]))
