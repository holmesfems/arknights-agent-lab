"""All six bird pairs before the third Closure. Replay conditioned on one pre-Knife gauge."""
from live_compare import *
from wait_stone import WaitStone,ProcessPoolExecutor,Counter
from itertools import product
A=recorded_actions(align_ready(rows(68))[0])
def chart(cage=104,stone=(6,2),drone=(5,0),mag=145.35,bag=151,ines=155.7,stone_t=107.28,closure=141.1):
    times={27:cage,31:stone_t,32:stone_t,33:114.75,34:120.55,35:126.35,36:131,37:135.4,38:closure,39:139.8,40:mag}
    pos={31:stone,32:drone}
    a=[dict(e,t=times.get(i,e['t']),pos=list(pos[i])) if i in pos else dict(e,t=times.get(i,e['t'])) for i,e in enumerate(A)]
    times={41:bag,42:bag+.8,43:ines,44:ines+.35,48:max(178,cage+70.5)}
    a.extend(dict(e,t=round(times.get(i,e['t']),6)) for i,e in enumerate(T['events']) if i>=41)
    return sorted(a,key=lambda e:e['t'])
def setup(a,seed=1791,phase=461):
    b=WaitStone(start(dict(T,events=a),seed,'launch').plan);b.interval_f=9
    if b.run(500,pause=104.811)!=b or b.dp!=16:raise ValueError((b.t,b.errors,b.dp))
    b.rec.phase=phase
    return b
def batch(job):
    cage,stone,drone=job
    a=chart(*job)
    b=setup(a)
    if b.run(500,pause=140.3)!=b:return [[job,b.t,b.kills,b.errors[:1]]]
    out=[]
    for mag in [141,142,143,144,145,146,147]:
        c=b.fork(dict(b.plan,events=chart(*job,mag)))
        if c.run(500,pause=149)!=c:continue
        coins=[r for r in c.log if r['event']=='coin']
        for bag in [149.3,150,150.7,151.4,152.1,152.8,153.5,154.2]:
            d=c.fork(dict(c.plan,events=chart(*job,mag,bag)))
            d.run(500,pause=181)
            shots=[r['target'] for r in d.log if r['event']=='coin' and r['id']==31]
            out.append([[*job,mag,bag],d.t,d.kills,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',shots])
            if d.t>=180:break
            if d.leaks and d.t<bag:break
    return out
if __name__=='__main__':
    jobs=product([103.4,104,104.6],[(6,2),(7,3),(7,2)],[(5,0),(6,0),(7,0)])
    with ProcessPoolExecutor(6) as pool:
        data=sum(pool.map(batch,jobs),[])
    print(len(data),Counter(str(r[3]) for r in data).most_common(6),sorted(data,key=lambda r:-r[1])[:3])
    (HERE/'six.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
