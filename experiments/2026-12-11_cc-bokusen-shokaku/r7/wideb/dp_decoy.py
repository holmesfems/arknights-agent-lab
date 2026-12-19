"""Expose a bait drone before Ines loses concealment, keeping the second pulse near center."""
from dp_aim import *
def decoy(pos):
    b=setup(1762,103)
    a=plan2(5610,6060,-6,5676)
    c=b.fork(dict(b.plan,events=a))
    assert c.run(500,pause=160)==c
    rows=[]
    for q in [(3,1),(4,2),(7,0),(7,2),(5,0)]:
        for man in [5540,5610,5630]:
            p=plan2(man,6060,-6,5676)
            p[45]=dict(p[45],pos=list(pos))
            p[49]=dict(p[49],pos=list(q))
            d=c.fork(dict(c.plan,events=p))
            r=outcome(d)
            rows.append((pos,q,man,*r,[x['name'] for x in d.log if x['event']=='death' and x['t']>175 and x['name'] in ('マントラ','トラゴーディア')]))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=sum(pool.map(decoy,[(3,1),(4,2),(4,3),(5,0),(6,0),(6,1),(6,2),(7,0),(7,1),(7,2),(8,0),(9,2)]),[])
    (HERE/'dp_decoy.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    print(Counter(r[4] for r in rows),sorted(rows,key=lambda r:-r[3])[:4],len([r for r in rows if r[3]>225 and not r[-1]]))
