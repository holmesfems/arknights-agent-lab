from fork119 import *
A=read('base120')
def build(pos,t,d,center,trago):
    return edit(A,{162.5:dict(pos=list(d)),165.5:dict(pos=list(center)),173.69:trago},[stone(t,*pos)])
def batch(pos):
    g=snap(A,153.89)
    out=[]
    for t in (154,154.25,154.6,154.9,155.2,155.5):
        p=build(pos,t,(7,0),(3,3),174.3)
        b=test(g,p,162.5)
        if b.errors or b.leaks:continue
        j=freeze(b)
        for d in ((7,0),(7,1),(6,0),(3,1)):
            for center in ((3,3),(3,0),(3,2),(4,3)):
                q=build(pos,t,d,center,174.3)
                h=test(j,q,174.15)
                if h.errors or h.leaks:
                    out.append([[pos,t,d,center,174.3],result(h)]);continue
                k=freeze(h)
                for tr in (174.2,174.5,175.1,176):
                    z=test(k,build(pos,t,d,center,tr),222)
                    out.append([[pos,t,d,center,tr],result(z)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(7,0),(8,0),(9,0),(6,0),(7,1),(8,1),(6,1),(9,1)]),[])
    save('gate120',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:4])
