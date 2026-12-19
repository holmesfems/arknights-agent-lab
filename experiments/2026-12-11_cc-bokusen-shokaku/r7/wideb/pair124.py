from fork119 import *
A=read('near124')
def build(first,d,u,pos,m):
    return edit(A,{190:dict(t=first,pos=list(d)),196.1:dict(t=u,pos=list(pos)),213.5:m})
def batch(d):
    g=snap(A,189)
    out=[]
    for first in (189.5,190,191.5,192,192.3):
        for u in (196.1,196.4):
            if u-first<4:continue
            for pos in ((9,3),(9,4),(9,5)):
                b=test(g,build(first,d,u,pos,213.5),213)
                if b.errors or b.leaks:continue
                j=freeze(b)
                for m in (213,213.5,213.8,214):
                    args=[first,d,u,pos,m]
                    h=test(j,build(*args),268)
                    out.append([args,result(h),[round(h.enemies[i]['hp']) if i in h.enemies else 0 for i in (42,43,44)]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(9,3),(9,4),(9,5),(8,3),(8,5),(7,4)]),[])
    save('pair124',rows)
    print(Counter(x[1][2] for x in rows),sorted([x for x in rows if not x[1][3]],key=lambda x:-x[1][0])[:3])
