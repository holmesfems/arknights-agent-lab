"""Use the restored mountain to detour the top wave, then hold for fourth cage."""
from crossing import chart as base, WaitStone, HERE, json, ProcessPoolExecutor, product, Counter

SPEC=(160.5,178,185,203,(7,0),(6,1),192,[3,5,8,5,8,7,5,3])
P=base(SPEC)
for e in P['events']:
    if e['t']==109.65 and e['op']=='retreat':
        e['t']=109.8

def chart(spec):
    drone,first,second,start,mag=spec
    a=P['events'][:]
    if drone:a.append(dict(t=219,op='device',value='Drone',cost=3,pos=list(drone)))
    for j,q in enumerate((first,second,(3,0),(3,0))):
        if q:a.append(dict(t=round(start+j*4.1,3),op='device',value='Stone',cost=2,pos=list(q)))
    a.extend([dict(t=248.25,op='skill',name='トラゴーディア',slot=3),
              dict(t=mag,op='skill',name='マゼラン',slot=1),
              dict(t=265.3,op='skill',name='マントラ',slot=3)])
    return dict(P,events=sorted(a,key=lambda e:e['t']))

def batch(job):
    seed,specs=job
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    if b.run(500,pause=218.5)!=b:
        return [(round(b.t,3),b.kills,0,'prefix')]*len(specs)
    out=[]
    for spec in specs:
        c=b.fork(dict(chart(spec),seed=seed))
        r=c.run(500)
        alive=len(c.units.keys() & c.load.keys())
        out.append((round(c.t,3),c.kills,alive,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return out

if __name__=='__main__':
    specs=list(product([(),(3,1),(3,2),(4,2),(3,3)],[(3,0),(9,5),(9,4),(9,3),(3,1),(3,2)],[(3,0),(3,1),(9,4),(9,5),(3,2)],[224.6,225,225.5,226,227,228,229,230],[248.45]))
    with ProcessPoolExecutor(9) as pool:
        rows=sum(pool.map(batch,[(136,specs[i:i+24]) for i in range(0,len(specs),24)]),[])
        result=sorted(zip(rows,specs),key=lambda x:(x[0][0],x[0][1]),reverse=True)
        print(len(rows),Counter(r[-1] for r in rows),result[0],flush=True)
        (HERE/'detour_train.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
        top=[s for _,s in result[:12]]
        checks=list(pool.map(batch,[(s,top) for s in range(320,344)]))
        (HERE/'detour_check.json').write_text(json.dumps([top,checks],ensure_ascii=False),'utf8')
        print(Counter(r[-1] for row in checks for r in row),max(r[0] for row in checks for r in row))
