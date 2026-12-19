from late98 import *

def batch(seed):
    a=timing()
    b=replay82(sorted(a,key=lambda e:e['t']),seed)
    b.shape='tile'
    if b.run(500,pause=161)!=b:return []
    c=b.fork(dict(b.plan,events=path(a)))
    if c.run(500,pause=191)!=c:return []
    out=[]
    for start in (196.1,200.15,204.2,208.25):
        for count in range(1,5):
            for early in (False,True):
                z=a.copy()
                if early:z[52]=dict(a[52],pos=[3,0])
                end=start+4.1*(count-1)
                q=path(z,[53,61,62]+[i for i in (52,54,56,57,59,60,63) if start-.2<=a[i]['t']<=end+4.04 or i in (57,59)])
                for n in range(count):
                    t=round(start+4.1*n,2)
                    q.extend([dict(op='device',value='RemoveStone',pos=[2,0],t=t-.11,cost=0),dict(a[46],pos=[2,0],t=t)])
                d=c.fork(dict(c.plan,events=sorted(q,key=lambda e:e['t'])))
                d.run(500,pause=249)
                out.append([seed,(start,count,early),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3100,3116)),[])
    (HERE/'recycle98.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (240,230,220,210,200)],k,Counter((x[2],x[3]) for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:8]:print(row)
