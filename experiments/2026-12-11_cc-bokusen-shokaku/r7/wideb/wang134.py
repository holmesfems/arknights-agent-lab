from fork119 import *
A=read("wang134")
def batch(t):
    p=edit(A,{231.2:231.2})
    g=snap(p,t)
    rows=[(p,g)]
    out=[]
    for i in range(10):
        new=[]
        for p,g in rows:
            for d in [(3,0),(5,0),(6,0),(2,0),(7,0),(7,3),(3,3),None]:
                q=edit(p,{},[stone(t,*d)]) if d else p
                b=test(g,q,round(t+4.12,3))
                if b.errors:continue
                if b.leaks:
                    if b.t>=285:out.append([q['events'][len(A['events']):],result(b)])
                    continue
                risk=sum((e['hp']/e['max_hp']+.15)/(.15+max(0,e['remaining']))**2 for e in b.enemies.values() if e['id']<57)
                new.append((risk+len(result(b)[3])*.5-b.dp*.003,q,freeze(b)))
        if not new:break
        t=round(t+4.12,3)
        rows=[(q,g) for _,q,g in sorted(new,key=lambda k:k[0])[:14]]
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:rows=sum(pool.map(batch,[263.5,264.5,265.5,266.5,268,269,270,271]),[])
    save('wang134scan',rows)
    print(len(rows),sorted(rows,key=lambda r:-r[1][0])[:1])

