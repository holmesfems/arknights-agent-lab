"""Fine sweep of the burst with drone on (7,1) to preserve the mountain."""
from dp_triple import *
def pin(man,mag,delta):
    return sorted([dict(e,t=round(man/30,7)) if e['t']==185 else e for e in triple((7,1),mag,delta)],key=lambda e:e['t'])
def check(man):
    b=setup(1762,103)
    c=b.fork(dict(b.plan,events=pin(man,6060,-6)))
    if c.run(500,pause=190)!=c:return []
    rows=[]
    for delta in [-12,-6,0]:
        d=c.fork(dict(c.plan,events=pin(man,6060,delta)))
        if d.run(500,pause=201)!=d:continue
        for mag in range(6048,6076,2):
            a=d.fork(dict(d.plan,events=pin(man,mag,delta)))
            out=outcome(a)
            rows.append((man,mag,delta,*out))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=sum(pool.map(check,range(5490,5691,10)),[])
    (HERE/'dp_pin.json').write_text(json.dumps(rows),'utf8')
    print(len(rows),Counter(x[-1] for x in rows),sorted(rows,key=lambda r:-r[-2])[:4])
