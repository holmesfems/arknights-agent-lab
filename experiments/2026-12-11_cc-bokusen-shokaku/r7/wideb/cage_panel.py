"""Run the last cage timings across examples which reached the fourth cast."""
from timing_panel import WaitStone, HERE, json, ProcessPoolExecutor, product, Counter, P, rank
from random import Random

def chart(spec,plan=P):
    tr,mag,dr,mt,st=spec
    times={248.06:tr,249:mag,255:dr,264.1:st,267:mt}
    a=[dict(e,t=times.get(e['t'],e['t'])) for e in plan['events']]
    return dict(plan,events=sorted(a,key=lambda e:e['t']))

def batch(job):
    seed,specs=job
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    if b.run(500,pause=248)!=b:
        return [(round(b.t,3),b.kills,0,'prefix')]*len(specs)
    out=[]
    for spec in specs:
        c=b.fork(dict(chart(spec),seed=seed))
        r=c.run(500)
        alive=len(c.units.keys() & c.load.keys())
        out.append((round(c.t,3),c.kills,alive,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return out

if __name__=='__main__':
    specs=[(248.06,249,255,267,264.1)]+Random(88).sample(list(product(
        [248.06,248.12,248.18],[249,250,251,251.4],[254.65,255,258],
        [265.2,265.6,266,266.6,267,267.4,268,269,270,271,272,274],[263.9,264.2,264.8])),100)
    seeds=[136,459,465,467,481,488,490,497,504,519]
    with ProcessPoolExecutor(8) as pool:
        data={s:[] for s in seeds}
        jobs=[(s,specs[i:i+26]) for s in seeds for i in range(0,len(specs),26)]
        for (s,_),rows in zip(jobs,pool.map(batch,jobs)):
            data[s]+=rows
        def score(rows):
            return tuple(sum(t>=gate for t,*_ in rows) for gate in (294,282,300,320))+ (round(sum(t for t,*_ in rows),2),)
        result=sorted([(score(rows),spec,rows) for spec,rows in zip(specs,zip(*data.values()))],reverse=True)
        print(result[0],Counter(r[-1] for _,_,rows in result for r in rows),flush=True)
        (HERE/'cage_train.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
