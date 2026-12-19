"""Test whether Ines ending stealth earlier separates the two incoming hits."""
from dp_pin import *
def plan2(man,mag,shift,ines):
    a=pin(man,mag,shift)
    return sorted([dict(e,t=round(ines/30,7)) if i==51 else dict(e,t=242.2,pos=[3,0]) if i==68 else dict(e,t=246.3) if i==69 else e for i,e in enumerate(a)],key=lambda e:e['t'])
def sweep2(job):
    b=setup(1762,103)
    c=b.fork(dict(b.plan,events=plan2(*job,5676)))
    if c.run(500,pause=185)!=c:return []
    rows=[]
    for ines in range(5580,5821,6):
        d=c.fork(dict(c.plan,events=plan2(*job,ines)))
        r=outcome(d)
        rows.append((*job,ines,*r,[e['name'] for e in d.log if e['event']=='death' and e['t']>175 and e['name'] in ('マントラ','トラゴーディア')]))
    return rows
if __name__=='__main__':
    jobs=[(man,mag,shift) for man,mag,shift,t,r in json.loads((HERE/'dp_pin.json').read_text()) if t==237.8]
    with ProcessPoolExecutor(8) as pool:
        rows=sum(pool.map(sweep2,jobs[:12]),[])
    (HERE/'dp_aim.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    print(len(jobs),Counter(r[5] for r in rows),sorted(rows,key=lambda r:-r[4])[:4])
