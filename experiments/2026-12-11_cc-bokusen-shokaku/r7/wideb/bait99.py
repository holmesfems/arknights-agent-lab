"""Change first drone after cage, compare the two coin waves to A98."""
from late98 import *

def batch(seed):
    a=timing()
    a[52]=dict(a[52],pos=[3,0])
    b=replay82(sorted(a,key=lambda e:e['t']),seed)
    b.shape='tile'
    if b.run(500,pause=161)!=b:return []
    c=b.fork(dict(b.plan,events=path(a)))
    if c.run(500,pause=178)!=c:return []
    out=[]
    for t in (178.7,181.6,188.6,195.5,198.1):
        for x,y in ((7,0),(7,1),(6,1),(8,0),(3,1),(0,2)):
            z=a.copy()
            z[48]=dict(a[48],pos=[x,y],t=t)
            d=c.fork(dict(c.plan,events=path(z,(53,57,59,61))))
            d.run(500,pause=231)
            out.append([seed,(t,x,y),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                [(e['t'],e['id'],e['target']) for e in d.log if e['event']=='coin' and e['t']>178],
                [(e['t'],e['name']) for e in d.deaths if e['t']>178]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3100,3116)),[])
    (HERE/'bait99.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (225,220,215,210,200)],k,Counter(x[3] for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:8]:print(row)
