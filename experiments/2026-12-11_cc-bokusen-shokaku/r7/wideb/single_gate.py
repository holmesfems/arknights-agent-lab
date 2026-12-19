"""One upper stone only. Reuse A82 opening with observed gauge."""
from return84 import *
def batch(seed):
    a=chart(104,(6,2),(5,0),142,150.65,stone_t=108.5)
    ts={42:152.5,45:157.4,46:157.4,48:175.5,50:181,74:265.2}
    a=[dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a)]
    b=replay82(a,seed)
    out=[]
    for t in [157.4,159,160.5,162.7]:
        q=[dict(e,t=t) if i==46 else e for i,e in enumerate(a)]
        c=b.fork(dict(b.plan,events=q))
        c.shape='tile'
        if c.run(500,pause=165)!=c:
            out.append([seed,t,'blocked',c.t,c.errors[0]['reason'] if c.errors else c.leaks[0]['id']])
            continue
        for pos in (None,[4,2],[6,1],[7,0]):
            p=[dict(e,t=167,pos=pos) if i==47 else e for i,e in enumerate(q) if i!=47 or pos]
            d=c.fork(dict(c.plan,events=p))
            if d.run(500,pause=176)==d:
                d.shape='base'
                d.run(500,pause=250)
            out.append([seed,t,str(pos),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
    return out

def replay82(a,seed):
    b=setup(a,seed)
    assert b.run(500,pause=139)==b
    b=branch(b,21,False)
    assert b.run(500,pause=147)==b
    return trial(b,*TIMES[79],3.97,.6,0,.18,1.13,resume=True)

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3100,3132)),[])
    (HERE/'single_gate.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for t,pos in sorted(set((x[1],x[2]) for x in data)):
        g=[x for x in data if x[1:3]==[t,pos]]
        print(t,pos,len(g),[sum(x[3]>k for x in g) for k in (175,200,220,249)],Counter(x[4] for x in g).most_common(2))
