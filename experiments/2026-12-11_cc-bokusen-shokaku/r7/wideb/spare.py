"""Spend the spare stone charges before fish 38 reaches the cages."""
from timing_panel import WaitStone, HERE, json, ProcessPoolExecutor, product, Counter, P
from random import Random

def chart(spec):
    t1,p1,t2,p2,m,mag=spec
    a=[dict(e,t=m) if e['t']==185 else dict(e,t=mag) if e['t']==203 else e for e in P['events']]
    for t,pos in [(t1,p1),(t2,p2)]:
        if pos:a.append(dict(op='device',t=t,pos=list(pos),cost=2,value='Stone'))
    return dict(P,events=sorted(a,key=lambda e:e['t']))

def batch(job):
    seed,specs,stop=job
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    b.run(500,pause=171)
    out=[]
    for spec in specs:
        c=b.fork(dict(chart(spec),seed=seed))
        if stop:
            c.run(500,pause=stop)
        else:c.run(500)
        alive=len(c.units.keys() & c.load.keys())
        out.append((round(c.t,3),c.kills,alive,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'alive'))
    return out

def panel(pool,specs,seeds,stop):
    data={s:[] for s in seeds}
    jobs=[(s,specs[i:i+14],stop) for s in seeds for i in range(0,len(specs),14)]
    for (s,_specs,_),rows in zip(jobs,pool.map(batch,jobs)):
        data[s]+=rows
    def score(rows):
        return tuple(sum(t>=gate and alive>=5 for t,k,alive,_ in rows) for gate in (260,240,218,208))+ (round(sum(t+k for t,k,*_ in rows),2),)
    result=sorted([(score(rows),spec,rows) for spec,rows in zip(specs,zip(*data.values()))],reverse=True)
    print(result[0][:2],Counter(r[3] for r in result[0][2]),flush=True)
    return result

if __name__=='__main__':
    pool1=[(0,())]+list(product([171.3,173.6,175.8,177.5],[(3,0),(6,1),(7,1),(8,0)]))
    pool2=[(0,())]+list(product([180.5,182,184.4,186.5,187.7],[(3,0),(6,1),(7,1),(8,0)]))
    specs=Random(870).sample([(*i,*j,m,g) for i,j,m,g in product(pool1,pool2,[185,187],[201.5,203]) if not j[0] or j[0]-i[0]>=4.05],240)
    with ProcessPoolExecutor(9) as pool:
        rows=panel(pool,specs,[136,456,459,460,463],220)
        (HERE/'spare_train.json').write_text(json.dumps(rows),'utf8')
        panel2=panel(pool,[s for _,s,_ in rows[:10]],range(584,608),0)
        (HERE/'spare_check.json').write_text(json.dumps(panel2),'utf8')
