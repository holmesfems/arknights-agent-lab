from fork119 import *
A=read('clean125')
def plan(t,p,tr,drop,mag=259):
    return edit(A,{240.4:dict(t=t,pos=list(p)) if p else None,244.65:tr,236.8:None if drop else 236.8,259:mag})
def batch(job):
    p,drop=job
    g=snap(A,236.75)
    out=[]
    for t in (240.4,240.7,241,241.5,242,242.5,243):
        h=test(g,plan(t,p,244.65,drop),244.5)
        if h.errors or h.leaks:continue
        j=freeze(h)
        for tr in (244.55,244.65,244.8,245,245.25,245.5,246,246.5,247,247.5):
            args=[t,p,tr,drop]
            b=test(j,plan(*args),283)
            out.append([args,result(b),any(x['event']=='capture' and x['pos']==(4,-1) for x in b.log)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(p,d) for p in ((3,0),(5,0),(6,0),(3,2),(4,3),()) for d in (0,1)]),[])
    save('rescue125',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:3])
