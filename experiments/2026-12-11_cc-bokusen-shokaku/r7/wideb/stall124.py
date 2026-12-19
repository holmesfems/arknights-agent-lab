from fork119 import *
A=read('clean124')
def build(t,p,u,q,v,r,w,z):
    return edit(A,{226.6:dict(t=t,pos=list(p)),230.8:dict(t=u,pos=list(q)),235:dict(t=v,pos=list(r)),239.2:dict(t=w,pos=list(z)),245:244.65,251:259,296.5:304.5,341.7:350.2})
spots=((3,0),(5,0),(6,0),(9,5))
def batch(job):
    t,p=job;g=snap(A,226.4)
    a=test(g,edit(A,{226.6:dict(t=t,pos=list(p)),230.8:None}),t+4.05)
    if a.errors or a.leaks:return []
    j=freeze(a)
    out=[]
    for off in (4.1,4.6,5.2):
        u=round(t+off,3)
        for q in spots:
            v=round(u+4.1,3);w=round(v+4.1,3)
            h=test(j,build(t,p,u,q,v,q,w,q),v)
            if h.errors or h.leaks:continue
            k=freeze(h)
            for r in spots:
                b=test(k,build(t,p,u,q,v,r,w,r),w)
                if b.errors or b.leaks:continue
                l=freeze(b)
                for z in spots+((3,2),(4,3)):
                    args=[t,p,u,q,v,r,w,z]
                    c=test(l,build(*args),310)
                    out.append([args,result(c)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(t,p) for p in spots for t in (226.5,226.75,227,227.25,227.5,227.75,228,228.25,228.5,228.75,229)]),[])
    save('stall124',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:3])
