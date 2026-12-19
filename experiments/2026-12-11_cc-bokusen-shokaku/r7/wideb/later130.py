from fork119 import *
A=read('keep128')
def build(d,m,t,u,first,pos):
    return edit(A,{198.29999999999998:dict(pos=list(d)),214:m,216.39999999999998:None,227:dict(t=t,pos=list(first)),232.2:dict(t=u,pos=list(pos)),234.49999999999997:dict(t=max(m+15.15,229.2),pos=[8,2]),236.3:u+4.1,240.4:u+8.2})
def batch(d):
    g=snap(A,198.25)
    out=[]
    for m in (211,212,213,213.5,214,214.5,215,215.5,216,217,218,219,220,221,222):
        q=build(d,m,227,232.2,(5,0),(3,0))
        h=test(g,q,226.75)
        if h.errors or h.leaks:continue
        j=freeze(h)
        for t in (226.8,227.2,227.6,228,228.4):
            for first in ((5,0),(3,0),(6,0)):
                b=test(j,build(d,m,t,t+4.1,first,(3,0)),t+4.05)
                if b.errors or b.leaks:continue
                k=freeze(b)
                for delta in (4.1,4.55,5.1):
                    args=[d,m,t,t+delta,first,(3,0)]
                    z=test(k,build(*args),252)
                    out.append([args,result(z)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(3,0),(3,1),(5,0),(6,0),(6,1),(7,0),(5,2),(3,2),(4,3)]),[])
    save('later130',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:3])
