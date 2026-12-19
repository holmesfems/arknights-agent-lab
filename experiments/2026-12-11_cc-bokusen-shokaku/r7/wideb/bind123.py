from fork119 import *
A=read('clean123')
def build(d,m,u,s,t,p):
    extra=[dict(P['events'][56],pos=list(p),t=u+18.15)] if p else []
    return edit(A,{208.9:dict(t=u,pos=list(d)),214:None,226.6:dict(pos=list(s),t=t)},[stone(214,9,5),dict(t=m,op='skill',name='マゼラン',slot=1)]+extra)
def batch(job):
    d,u=job
    g=snap(A,199.5)
    out=[]
    for m in (208,210,212,213,213.5,214,214.5,215,216,217,218):
        q=build(d,m,u,(9,5),226.6,())
        h=test(g,q,217.7)
        if h.errors or h.leaks:continue
        j=freeze(h)
        for p in ((),(3,0),(5,0),(3,1)):
            if p==d:continue
            for s in ((9,5),(3,0),(5,0),(6,0)):
                if s==p or s==d:continue
                b=test(j,build(d,m,u,s,226.6,p),258)
                out.append([[d,m,u,s,226.6,p],result(b),[round(b.enemies[i]['hp']) if i in b.enemies else 0 for i in (42,43,44)]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(d,u) for d in ((6,0),(5,0),(3,0),(6,1),(3,1),(7,0)) for u in (199.6,208.9)]),[])
    save('bind123',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:3])
