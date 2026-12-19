from fork119 import *
A=read('late122')
def build(d,a,c,t,m):
    return edit(A,{192:dict(t=t,pos=[9,d]),196.1:dict(t=196.3,pos=[9,a]),200.45:dict(pos=list(c)),213:m})
def batch(job):
    d,a=job
    g=snap(A,189)
    out=[]
    for t in (190,191.5,192.15):
        p=build(d,a,(8,0),t,213)
        h=test(g,p,200.4)
        if h.errors or h.leaks:continue
        j=freeze(h)
        for c in ((8,0),(9,3),(9,4),(9,5)):
            q=build(d,a,c,t,213)
            h=test(j,q,209)
            if h.errors or h.leaks:continue
            k=freeze(h)
            for m in (209,211,212,213,214,215,216,217):
                b=test(k,build(d,a,c,t,m),251)
                out.append([[d,a,c,t,m],result(b),[round(b.enemies[i]['hp']) if i in b.enemies else 0 for i in (42,43,44)]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(d,a) for d in (3,4,5) for a in (3,4,5)]),[])
    save('sky122',rows)
    print(Counter(x[1][2] for x in rows),sorted([x for x in rows if not x[1][3]],key=lambda x:-x[1][0])[:4])
