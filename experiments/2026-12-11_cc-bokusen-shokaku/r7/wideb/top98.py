from late98 import *

def batch(seed):
    a=timing()
    b=replay82(sorted(a,key=lambda e:e['t']),seed)
    b.shape='tile'
    if b.run(500,pause=161)!=b:return []
    c=b.fork(dict(b.plan,events=path(a)))
    if c.run(500,pause=191)!=c:return []
    out=[]
    for i in (51,52,54,56,57):
        for x in (3,4):
            for j in (None,3,4,6):
                if j==x:continue
                z=a.copy()
                z[i]=dict(a[i],pos=[x,0])
                if j:z[59]=dict(a[59],pos=[j,0])
                skip=[53,61]+([] if i==57 else [57])+([] if j else [59])
                d=c.fork(dict(c.plan,events=path(z,skip)))
                d.run(500,pause=249)
                out.append([seed,(i,x,j or 0),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3100,3116)),[])
    (HERE/'top98.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (240,230,220,210,200)],k,Counter((x[2],x[3]) for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:8]:print(row)
