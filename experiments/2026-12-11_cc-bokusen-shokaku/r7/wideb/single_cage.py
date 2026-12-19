"""Delay the cage and test the position of the second drone."""
from single_late import *

def search(seed):
    a=chart(104,(6,2),(5,0),142,150.65,stone_t=108.5)
    ts={42:152.5,45:157.4,46:160.5,48:175.5,50:181,74:265.2}
    a=[dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a) if i!=47]
    b=replay82(a,seed)
    b.shape='tile'
    if b.run(500,pause=174)!=b:return []
    b.shape='base'
    out=[]
    for t in [174.6,175,175.5,176,176.5,177,177.5,178,178.5,179,180]:
        q=sorted([dict(e,t=t) if i==47 else e for i,e in enumerate(a)],key=lambda e:e['t'])
        c=b.fork(dict(b.plan,events=q))
        if c.run(500,pause=197)!=c:continue
        for pos in ([6,1],[7,1],[3,0],[4,2],[8,1]):
            p=[dict(e,pos=pos) if i==53 else e for i,e in enumerate(q)]
            d=c.fork(dict(c.plan,events=p))
            d.run(500,pause=250)
            out.append([seed,t,pos,d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                        [r['t'] for r in d.log if r['event']=='coin' and r['id']==40]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(search,[3106,3104,3115,3118,3121,3122]),[])
    (HERE/'single_cage.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(x[4] for x in data),sorted(data,key=lambda x:-x[3])[:5])
