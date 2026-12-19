"""Compare middle timing on several RNG paths, preserving a full clear input."""
from early import WaitStone, HERE, json, ProcessPoolExecutor, product, Counter
from statistics import mean
P=json.loads((HERE/'first_clear.json').read_text('utf8'))

def chart(spec):
    tr,man,ines,mag=spec
    times={178:tr,185:man,189.2:ines,203:mag}
    a=[dict(e,t=times.get(e['t'],e['t'])) for e in P['events']]
    return dict(P,events=sorted(a,key=lambda e:e['t']))

def batch(job):
    seed,specs=job
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    if b.run(500,pause=174.1)!=b:
        return [(round(b.t,3),b.kills,0,'prefix')]*len(specs)
    out=[]
    for spec in specs:
        c=b.fork(dict(chart(spec),seed=seed))
        r=c.run(500)
        alive=len(c.units.keys() & c.load.keys())
        out.append((round(c.t,3),c.kills,alive,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return out

def rank(rows):
    return tuple(sum(t>=gate for t,*_ in rows) for gate in (300,270,250,220))+ (round(mean(t for t,*_ in rows),2),)
if __name__=='__main__':
    specs=list(product([176,177,178],[182,184,185,186,187],[189.2,190],[198.4,199.5,200.5,201.5,202,202.5,203]))
    seeds=[136,456,458,459,460,463,465,466]
    with ProcessPoolExecutor(10) as pool:
        data={s:[] for s in seeds}
        jobs=[(s,specs[i:i+15]) for s in seeds for i in range(0,len(specs),15)]
        for (s,_),rows in zip(jobs,pool.map(batch,jobs)):
            data[s]+=rows
        result=sorted([(rank(rows),spec,rows) for spec,rows in zip(specs,zip(*data.values()))],reverse=True)
        print(result[0],max(result,key=lambda x:x[0][2])[:2],flush=True)
        (HERE/'timing_train.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
