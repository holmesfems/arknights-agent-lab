"""Compare the third Ines deployment, short holds and Magallan coverage."""
from final_wave import chart as wave, WaitStone, HERE, json, ProcessPoolExecutor, product, Counter
from random import Random

def chart(spec):
    t,skill,ret,first,second,mag,mantra=spec
    plan=wave((249,mantra,(3,1),255,248.06,0))
    a=plan['events']+[dict(t=t,op='deploy',name='イネス',pos=[5,0],facing='left'),
                      dict(t=round(t+skill,3),op='skill',name='イネス',slot=2),
                      dict(t=mag,op='skill',name='マゼラン',slot=1)]
    if ret:
        a.extend([dict(t=ret,op='retreat',name='イネス'),dict(t=round(ret+.2,3),op='device',cost=3,value='Drone',pos=[5,0])])
    for dt,pos in [(282.9,first),(287.2,second)]:
        if pos:a.append(dict(t=dt,op='device',cost=2,value='Stone',pos=list(pos)))
    return dict(plan,events=sorted(a,key=lambda e:e['t']))

BASE=(281.7,1.1,294,(3,3),(),294.6,267)
def batch(job):
    seed,specs=job
    b=WaitStone(dict(chart(specs[0]),seed=seed));b.interval_f=9
    if b.run(500,pause=265)!=b:
        return [(round(b.t,3),b.kills,0,'prefix')]*len(specs)
    out=[]
    for spec in specs:
        c=b.fork(dict(chart(spec),seed=seed))
        r=c.run(500)
        alive=len(c.units.keys() & c.load.keys())
        out.append((round(c.t,3),c.kills,alive,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return out

if __name__=='__main__':
    rng=Random(298)
    grid=list(product([281.6,281.75,282,282.3],[1.1,1.6,2.3],[0,290,292,294,295.5],
                      [(3,3),(4,2),(4,3)],[(3,1),(3,2),(4,2),(3,3),()],[294.2,295,296],[265.3,266,267,268,269,270]))
    specs=[BASE]+rng.sample(grid,1536)
    with ProcessPoolExecutor(9) as pool:
        rows=sum(pool.map(batch,[(136,specs[i:i+32]) for i in range(0,len(specs),32)]),[])
        result=sorted(zip(rows,specs),key=lambda x:(x[0][0],x[0][1],x[0][2]),reverse=True)
        print(len(rows),Counter(r[-1] for r in rows),result[0],max(result,key=lambda x:x[0][1]),flush=True)
        (HERE/'last_train.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
