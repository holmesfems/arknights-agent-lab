from fork119 import *
A=read('keep128')
def build(d,p,t,q,u,mode=2):
    extra=[dict(t=261.8,op='retreat',name='ウァン')]
    if mode==2:extra.append(dict(t=261.8,op='retreat',name='クロージャ'))
    return edit(A,{234.49999999999997:dict(pos=list(d)),255:stone(t,*p) if p else None,259.1:stone(u,*q) if q else None,261.8:None,262.55:262.15},extra)
def batch(d):
    g=snap(A,234)
    out=[]
    h=test(g,build(d,(),0,(),0),244.45)
    if h.errors or h.leaks:return []
    j=freeze(h)
    for p in ((9,3),(9,4),(9,5),()):
        for t in ((245,247,250,252,253,254,255,256) if p else [245]):
            h=test(j,build(d,p,t,(),0),t+4)
            if h.errors or h.leaks:continue
            k=freeze(h)
            for q in ((7,0),(8,0),()):
                for u in ([t+4.1,258,259,260] if q else [260]):
                    if u<t+4:continue
                    for mode in (1,2):
                        args=[d,p,t,q,u,mode]
                        b=test(k,build(*args),304)
                        if not b.errors and not result(b)[3]:
                            out.append([args,result(b)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(8,2),(8,3),(7,1),(7,2),(8,1),(7,3)]),[])
    save('save129',rows)
    print(Counter(x[0][-1] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:3])
