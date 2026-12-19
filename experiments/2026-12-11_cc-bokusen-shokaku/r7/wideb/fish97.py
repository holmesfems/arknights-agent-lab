"""After freeing the center, compare upper lane stones and a cheaper drone sequence."""
from side96 import *

def batch(seed):
    a=plan()
    b=replay82(a,seed)
    b.shape='tile'
    b.run(500,pause=161)
    if b.errors or b.leaks:return []
    q=side(a,166.5)
    c=b.fork(dict(b.plan,events=q))
    if c.run(500,pause=176)!=c:return []
    c.shape='base'
    if c.run(500,pause=191)!=c:return []
    out=[]
    for i in [None,51,52,54,56,57,59]:
        for skip in ((),(53,),(61,),(53,61)):
            z=[dict(e,pos=[3,0]) if i and e==a[i] else e for e in q if all(e!=a[j] for j in skip)]
            d=c.fork(dict(c.plan,events=z))
            d.shape='tile'
            d.run(500,pause=235)
            out.append([seed,i,skip,round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3100,3112)),[])
    (HERE/'fish97.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for i,skip in set((r[1],r[2]) for r in data):
        g=[r for r in data if r[1:3]==[i,skip]]
        scores.append(([sum(x[3]>t for x in g) for t in (220,225,230,234)],str(i),skip,Counter(r[4] for r in g)))
    for row in sorted(scores,reverse=True)[:6]:print(row)
