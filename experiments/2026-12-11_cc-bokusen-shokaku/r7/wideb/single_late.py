"""Single-gate plan A85. Sweep next Ines activation against two coin throws."""
from single_gate import *

def opening(seed):
    a=chart(104,(6,2),(5,0),142,150.65,stone_t=108.5)
    ts={42:152.5,45:157.4,46:160.5,48:175.5,50:181,74:265.2}
    a=[dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a) if i!=47]
    b=replay82(a,seed)
    b.shape='tile'
    if b.run(500,pause=176)==b:
        b.shape='base'
        b.run(500,pause=188)
    return b

def batch_late(seed):
    b=opening(seed)
    if b.errors or b.leaks:return []
    out=[]
    for i in range(7):
        t=round(189.2+.15*i,3)
        q=[dict(e,t=t) if e.get('name')=='イネス' and 189<e['t']<190 else e for e in b.plan['events']]
        c=b.fork(dict(b.plan,events=q))
        c.run(500,pause=294.3)
        out.append([seed,t,c.t,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch_late,range(3100,3164)),[])
    (HERE/'single_late.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for t in sorted(set(x[1] for x in data)):
        g=[x for x in data if x[1]==t]
        print(t,[sum(x[2]>k for x in g) for k in (200,220,230,290)],Counter(x[3] for x in g).most_common(4))
    print(sorted(data,key=lambda x:-x[2])[:5])
