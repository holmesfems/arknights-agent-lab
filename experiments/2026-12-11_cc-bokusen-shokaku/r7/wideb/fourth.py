"""Protect Mantra from the remaining air wave while holding for the fourth cage."""
from detour import chart as base, WaitStone, HERE, json, ProcessPoolExecutor, product, Counter

def chart(spec):
    t,first,second,third,fourth,fifth,dr=spec
    plan=base(((),first,second,t,248.22))
    a=[dict(e,pos=list(third)) if e['t']==round(t+8.2,3) else dict(e,pos=list(fourth)) if e['t']==round(t+12.3,3)
       else dict(e,t=248.06) if e['t']==248.25 else e for e in plan['events']]
    if fifth:a.append(dict(t=round(t+16.4,3),op='device',pos=list(fifth),cost=2,value='Stone'))
    if dr:a.append(dict(t=219,op='device',pos=list(dr),cost=3,value='Drone'))
    return dict(plan,events=sorted(a,key=lambda x:x['t']))

def batch(job):
    seed,specs=job
    b=WaitStone(dict(chart(specs[0]),seed=seed));b.interval_f=9
    if b.run(500,pause=218.5)!=b:
        return [(round(b.t,3),b.kills,0,0,'prefix')]*len(specs)
    out=[]
    for spec in specs:
        c=b.fork(dict(chart(spec),seed=seed))
        r=c.run(500)
        alive=len(c.units.keys() & c.load.keys())
        core=sum(n in c.units for n in ('トラゴーディア','マントラ','マゼラン'))
        out.append((round(c.t,3),c.kills,alive,core,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return out

if __name__=='__main__':
    specs=list(product([224.5,225,225.5,226,226.5,227],[(9,4),(9,5)],[(3,0)],[(9,4),(9,5)],[(3,1),(9,5)],[(3,1),(3,2),(3,3),(5,0),(0,2),(9,5),()],[(3,2),(),(3,3)]))
    with ProcessPoolExecutor(9) as pool:
        rows=sum(pool.map(batch,[(136,specs[i:i+16]) for i in range(0,len(specs),16)]),[])
        result=sorted(zip(rows,specs),key=lambda x:(x[0][0]>=248,x[0][3],x[0][0],x[0][1]),reverse=True)
        print(len(rows),Counter(r[-1] for r in rows),result[0],max(result,key=lambda x:x[0][0]),flush=True)
        (HERE/'fourth_train.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
        top=[s for _,s in result[:12]]
        checks=list(pool.map(batch,[(s,top) for s in range(344,368)]))
        (HERE/'fourth_check.json').write_text(json.dumps([top,checks],ensure_ascii=False),'utf8')
        print(Counter(r[-1] for row in checks for r in row),max(r[0] for row in checks for r in row))
