"""Place the first stone after an earlier Ines return. Compare follow-up positions."""
from coin_policy import *

def batch(seed):
    a=chart(104,(6,2),(5,0),137,150.65,stone_t=108.5)
    ts={30:108.51,33:114,42:152.5,43:152.6,44:152.95,45:152.61,46:152.62,48:175.5,50:181,74:265.2}
    a=sorted([dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a)],key=lambda x:x['t'])
    b=WaitStone(start(dict(T,events=a),seed,'launch').plan)
    b.interval_f=9
    assert b.run(500,pause=139)==b
    b=branch(b,21,False)
    assert b.run(500,pause=147)==b
    b.shape='tile'
    c=trial(b,*TIMES[79],3.97,.6,0,.18,1.13,resume=True)
    if c.run(500,pause=160)!=c:return [[seed,'early',[],c.t,c.errors or c.leaks]]
    out=[]
    for pos in [(3,0),(4,0),(7,0),(6,1),(4,2),(3,1)]:
        q=[dict(e,t=160.1,pos=list(pos)) if i==47 else e for i,e in enumerate(a)]
        d=c.fork(dict(c.plan,events=q))
        r=d.run(500,pause=176)
        accepted=[round(e['t'],2) for e in d.accepted if e.get('value')=='Stone' and 160<e['t']<176]
        if r==d:
            d.shape='base'
            d.run(500,pause=250)
        out.append([seed,str(pos),accepted,round(d.t,2),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(2900,2932)),[])
    (HERE/'gate_ines.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for tag in sorted(set(x[1] for x in data)):
        g=[x for x in data if x[1]==tag]
        print(tag,sum(bool(x[2]) for x in g),[sum(x[3]>t for x in g) for t in (175,200,220,249)],Counter(str(x[4]) for x in g).most_common(4))
