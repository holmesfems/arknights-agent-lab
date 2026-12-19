"""Pre-place the top pair while the lane is still clear."""
from coin_policy import *
def batch(seed):
    a=chart(104,(6,2),(5,0),145,150.65,stone_t=108.5)
    ts={30:108.51,33:114,42:152.5,48:175.5,50:181,74:265.2}
    a=sorted([dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a)],key=lambda x:x['t'])
    b=WaitStone(start(dict(T,events=a),seed,'launch').plan)
    b.interval_f=9
    assert b.run(500,pause=106.4)==b
    out=[]
    for i in (30,35,36,37,38):
        q=[dict(e,pos=[3,0]) if j==i else e for j,e in enumerate(a)]
        c=b.fork(dict(b.plan,events=q))
        c.shape='tile'
        if c.run(500,pause=139)==c:
            c=branch(c,21,False)
            if c.run(500,pause=147)==c:
                if 'トラゴーディア' in c.units:
                    try:c=trial(c,*TIMES[79],3.97,.6,0,.18,1.13,resume=True)
                    except (AssertionError,ValueError):continue
                    if c.run(500,pause=176)==c:
                        c.shape=b.shape
                        c.run(500,pause=250)
        out.append([seed,i,round(c.t,2),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'dead' if 'トラゴーディア' not in c.units else 'ok'])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(2900,2932)),[])
    (HERE/'gate_pre.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for tag in sorted(set(x[1] for x in data)):
        g=[x for x in data if x[1]==tag]
        print(tag,[sum(x[2]>t for x in g) for t in (146,175,200,220,249)],Counter(x[4] for x in g))
