"""Paired alternatives to an occupied top gate. Use full-tile occupancy only in the gate window."""
from coin_policy import *

def batch(seed):
    a=chart(104,(6,2),(5,0),145,150.65,stone_t=108.5)
    ts={30:108.51,33:114,42:152.5,48:175.5,50:181,74:265.2}
    a=sorted([dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a)],key=lambda x:x['t'])
    b=run_until_ines(a,seed,True,79)
    if b.run(500,pause=159.65)!=b:return []
    out=[]
    for pos,t in [((3,0),162.7),((3,0),160.5),((3,1),159.7),((4,2),160.5),((6,1),160.5),((7,0),160.5),(None,0)]:
        q=[dict(e,t=t,pos=list(pos)) if i==46 else e for i,e in enumerate(a) if pos or i!=46]
        c=b.fork(dict(b.plan,events=sorted(q,key=lambda e:e['t'])))
        c.shape='tile'
        r=c.run(500,pause=176)
        accepted=[round(e['t'],2) for e in c.accepted if e.get('value')=='Stone' and 159<e['t']<176]
        if r==c:
            c.shape=b.shape
            c.run(500,pause=250)
        out.append([seed,str(pos)+'@'+str(t),accepted,round(c.t,2),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(2900,2932)),[])
    (HERE/'gate_routes.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for tag in sorted(set(x[1] for x in data)):
        g=[x for x in data if x[1]==tag]
        print(tag,[sum(len(x[2])==n for x in g) for n in range(3)],[sum(x[3]>t for x in g) for t in (175,200,220,249)],Counter(x[4] for x in g))
