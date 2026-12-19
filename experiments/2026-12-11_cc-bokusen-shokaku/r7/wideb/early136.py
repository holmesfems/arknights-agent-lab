from fork119 import *
A=read('late134')
def build(d,t,e,u):
    return edit(A,{252:stone(t,*d)},[stone(u,*e)] if e else [])
def batch(d):
    g=snap(A,244.9)
    out=[]
    for t in (245,246,247,248,249,250,251,252,253,254,255,256):
        b=test(g,build(d,t,None,0),t+4)
        if b.errors or b.leaks:continue
        j=freeze(b)
        for e in [None,(9,3),(9,4),(9,5),(8,5),(8,3),(8,0),(7,3),(7,4),(7,5)]:
            for u in ([t+4.1,t+5.1,257.5,259.5,261.5] if e else [261.5]):
                if u<t+4:continue
                args=[d,t,e,u]
                h=test(j,build(*args),320)
                if h.t>=285 and not h.errors:out.append([args,result(h)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(9,3),(9,4),(9,5),(8,5),(8,3),(7,3),(7,5)]),[])
    save('early136',rows)
    print(len(rows),sorted(rows,key=lambda r:(-r[1][1],-r[1][0]))[:3])
