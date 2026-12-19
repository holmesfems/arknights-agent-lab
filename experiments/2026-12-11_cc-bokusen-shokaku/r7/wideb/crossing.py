"""Compare the rightmost stones before the 220s print and record surviving operators."""
from central import chart as base, WaitStone, HERE, json, ProcessPoolExecutor, product, Counter
from random import Random

def chart(spec):
    dr,tr,m,mag,second,third,start,seq=spec
    plan=base((dr,tr,m,mag,189.2,third))
    a=[dict(e,pos=list(second)) if e['t']==round(dr+18.2,3) else e for e in plan['events'] if e['t']<192 or e.get('value')!='Stone']
    a.extend(dict(op='device',value='Stone',cost=2,t=round(start+j*4.06,3),
                  pos=[9,k] if k in [3,5] else [k,0]) for j,k in enumerate(seq))
    return dict(plan,events=sorted(a,key=lambda e:e['t']))

def batch(job):
    seed,specs=job
    b=WaitStone(dict(chart(specs[0]),seed=seed));b.interval_f=9
    if b.run(500,pause=160.2)!=b:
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
    rng=Random(710)
    specs=[]
    for _ in range(1152):
        dr,tr,m,mag=rng.choice([(160.5,178,182,203),(161.3,174.166667,188,200),(160.5,178,185,203)])
        second,third=rng.choice([((7,1),(6,1)),((7,0),(6,1)),((8,0),(6,1)),((7,1),(6,0))])
        start=rng.choice([190,191,192,193,194,195])
        seq=[rng.choice([3,5,7,8]) for _ in range(6)]+[5,3,5,3]
        if second==(7,0):seq=[8 if i==7 else i for i in seq]
        if second==(8,0):seq=[7 if i==8 else i for i in seq]
        specs.append((dr,tr,m,mag,second,third,start,seq))
    with ProcessPoolExecutor(10) as pool:
        rows=sum(pool.map(batch,[(136,specs[i:i+16]) for i in range(0,len(specs),16)]),[])
        result=sorted(zip(rows,specs),key=lambda x:(x[0][0]>=225,x[0][0]+x[0][1]+x[0][3]*4),reverse=True)
        print(len(rows),Counter(r[-1] for r in rows),result[0],max(result,key=lambda x:x[0][0]),flush=True)
        (HERE/'crossing_train.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
        top=[s for _,s in result[:12]]
        checks=list(pool.map(batch,[(s,top) for s in range(296,320)]))
        (HERE/'crossing_check.json').write_text(json.dumps([top,checks],ensure_ascii=False),'utf8')
        print(Counter(r[-1] for row in checks for r in row),max(r[0] for row in checks for r in row))
