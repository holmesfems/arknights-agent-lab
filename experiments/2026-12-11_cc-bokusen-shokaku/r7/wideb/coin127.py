from fork119 import *
A=read('clean126')
def build(d,t,p,u,q,m=259):
    return edit(A,{234.49999999999997:dict(pos=list(d)),260:stone(t,*p),264.2:stone(u,*q),259:m})
def batch(d):
    g=snap(A,234)
    out=[]
    b=test(g,build(d,253,(9,3),257.1,(8,0)),248)
    if b.errors or b.leaks:return []
    j=freeze(b)
    for t in (248,250,251,252,253,254,255,256,257):
        for p in ((9,3),(9,4),(9,5),(8,0),(7,0)):
            h=test(j,build(d,t,p,t+4.1,(8,0)),t+4)
            if h.leaks or h.errors:continue
            k=freeze(h)
            for q in (((8,0),(7,0)) if p[1] else ((9,3),(9,4))):
                args=[d,t,p,t+4.1,q]
                b=test(k,build(*args),290)
                out.append([args,result(b),[(x['id'],round(x['t'],2),x['target'])for x in b.log if x['event']=='coin']])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(7,2),(7,1),(8,1),(8,2),(8,3),(7,3),(9,3),(6,1),(7,0),(8,0)]),[])
    save('coin127',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:(len(x[1][3]),-x[1][0]))[:2])
