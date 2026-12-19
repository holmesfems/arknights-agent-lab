from fork119 import *
A=read('phase138')
def batch(t):
    g=snap(A,t-1.6)
    out=[]
    for i in sorted(range(-45,76),key=abs):
        u=round(t+i/30,4)
        p=edit(A,{t:u})
        b=test(g,p,140)
        if not b.errors and not b.leaks:
            out.append((t,u,result(b)))
            break
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[114.75,120.55,126.35,131,135.4]),[])
    print(rows)
    if rows:
        t,u,r=min(rows,key=lambda x:abs(x[1]-x[0]))
        save('adjust139',edit(A,{t:u}))
