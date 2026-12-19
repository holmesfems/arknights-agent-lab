from fork119 import *
A=read('late134')
def build(t,d,u,e):
    return edit(A,{293.72:stone(t,*d),297.84:stone(u,*e)})
def batch(d):
    g=snap(A,285.4)
    out=[]
    for i in range(40):
        t=round(285.5+i*.25,2)
        h=test(g,build(t,d,301,(3,0)),t+4)
        if h.errors or h.leaks:continue
        j=freeze(h)
        for u in [295.5,296,296.5,297,297.5,298,298.5,299]:
            if u<t+4:continue
            for e in [(3,0),(5,0),(6,0),(7,0),(6,1),(2,0)]:
                args=[t,d,u,e]
                b=test(j,build(*args),317)
                if not b.errors and b.t>299:out.append([args,result(b)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(3,0),(5,0),(6,0),(7,0),(6,1),(2,0),(7,1),(8,0)]),[])
    save('end137',rows)
    print(len(rows),Counter(x[1][1] for x in rows),sorted(rows,key=lambda r:(len(r[1][3]),-r[1][1],-r[1][0]))[:3])
