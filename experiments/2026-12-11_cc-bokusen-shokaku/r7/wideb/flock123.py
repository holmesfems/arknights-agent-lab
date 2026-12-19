from fork119 import *
A=read('late122')
def build(pos,first,c,d,mag,gate):
    return edit(A,{192:dict(t=first,pos=list(pos)),196.1:dict(pos=list(c)),200.45:dict(pos=list(d)),213:mag,214:dict(pos=list(gate)),226.6:dict(pos=[9,5])})
def batch(pos):
    g=snap(A,189)
    out=[]
    for first in (190,191.8):
        for c in ((9,5),(9,3),(9,4)):
            for d in ((9,5),(9,3),(8,0)):
                p=build(pos,first,c,d,213,(9,5))
                h=test(g,p,210)
                if h.errors or h.leaks:continue
                j=freeze(h)
                for m in (210,212,213,214,215,216):
                    for gt in ((9,5),(7,0),(9,3)):
                        b=test(j,build(pos,first,c,d,m,gt),245)
                        out.append([[pos,first,c,d,m,gt],result(b),[round(b.enemies[i]['hp']) if i in b.enemies else 0 for i in (42,43,44)]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(9,3),(9,4),(9,5),(8,5),(8,3),(7,4)]),[])
    save('flock123',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:(-x[1][0],sum(x[2])))[:3])
