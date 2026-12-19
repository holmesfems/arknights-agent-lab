"""One shot per tile, compare late Magallan timings against A85 replay."""
from observe85 import observed,setup,branch,trial,ProcessPoolExecutor,HERE,json,Counter

def batch(seed):
    a=observed()
    assert [a[i]['op'] for i in [40,45,46]]==['skill','device','device']
    b=setup(a,seed)
    assert b.run(500,pause=139)==b
    b=branch(b,21,False)
    out=[]
    for mag,drone,stone in [(142,157.4,160.5),(142,157.4,159.6),(143.5,159,159.6),(145,160.5,160.5)]:
        times={40:mag,45:drone,46:stone}
        q=[dict(e,t=times.get(i,e['t'])) for i,e in enumerate(a)]
        c=b.fork(dict(b.plan,events=q))
        assert c.run(500,pause=147)==c
        c=trial(c,q[41]['t'],q[42]['t'],3.97,.6,0,.18,1.13,resume=True)
        c.shape='tile'
        c.run(500,pause=stone+.1)
        placed=any(x['ok'] and abs(x['t']-stone)<.01 for x in c.checks)
        if placed:
            c.run(500,pause=180)
        out.append([seed,mag,stone,placed,round(c.t,3),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else ('ok' if placed else 'unplaced')])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3100,3132)),[])
    (HERE/'gate90.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for m,t in sorted(set((x[1],x[2]) for x in data)):
        g=[x for x in data if x[1:3]==[m,t] and x[3]]
        print(m,t,len(g),sum(x[4]>=175.5 for x in g),Counter(x[5] for x in g))
