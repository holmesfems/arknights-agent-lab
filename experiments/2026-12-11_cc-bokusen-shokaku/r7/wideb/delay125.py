from fork119 import *
A=read('near124')
def build(t,p,d,m,first):
    return edit(A,{190:first,196.1:dict(t=t,pos=[9,p]),200.45:dict(t=t+4.08,pos=list(d)),204.55:t+8.16,208.8:t+12.24,213.5:m,214:max(213.4,t+16.32),218.2:max(217.5,t+20.4),222.4:max(221.6,t+24.48)})
def batch(job):
    p,d=job
    g=snap(A,189.9)
    out=[]
    for first in (190,192):
        for t in (196.2,196.7,197.1,197.5,197.9,198.2,198.4):
            h=test(g,build(t,p,d,213.5,first),212)
            if h.errors or h.leaks:continue
            j=freeze(h)
            for m in (212,213,213.5,214,214.5,215,216):
                args=[t,p,d,m,first]
                z=test(j,build(*args),270)
                out.append([args,result(z),[round(z.enemies[i]['hp']) if i in z.enemies else 0 for i in (42,43,44)]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(p,d) for p in (3,4,5) for d in ((9,5),(8,0),(7,0),(9,3))]),[])
    save('delay125',rows)
    print(Counter(x[1][2] for x in rows),sorted([x for x in rows if not x[1][3]],key=lambda x:-x[1][0])[:3])
