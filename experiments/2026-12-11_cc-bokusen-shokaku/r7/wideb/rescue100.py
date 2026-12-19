from gate100 import *

def rescue(a,pos,stay=False):
    z=a.copy()
    z[53]=dict(a[53],t=199.1,pos=list(pos))
    q=path(z,(57,59,61,62) if pos else (53,57,59,61,62))
    if not stay:q.append(dict(t=198.1,op='retreat',name='イネス'))
    return sorted(q,key=lambda e:e['t'])

def batch(seed):
    c=start100(seed)
    if c is None or c.run(500,pause=197)!=c:return []
    out=[]
    for pos in [(),(5,0),(6,1),(7,1),(0,2),(3,1),(7,0),(4,0),(5,1)]:
        for stay in (True,False):
            z=rescue(chart100(),pos,stay)
            d=c.fork(dict(c.plan,events=z))
            d.run(500,pause=236)
            out.append([seed,(pos,stay),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                        [(e['t'],e['name']) for e in d.deaths if e['t']>197]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3100,3116)),[])
    (HERE/'rescue100.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (230,220,215,210,200)],k,Counter(x[3] for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:10]:print(row)
