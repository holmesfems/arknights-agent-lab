"""Paired check of Magellan activation time. Compare on unchanged simulator state."""
from fork119 import *
A=read('late134')
M=[211,212,213,213.5,214,214.5,215]
def batch(s):
    p=dict(A,seed=s)
    b=step(Sim(p,False),210.95)
    if b.leaks or b.errors:return [s]+[result(b)]*len(M)
    g=freeze(b)
    return [s]+[result(test(g,edit(p,{214:m}),250)) for m in M]
if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool:
        rows=list(pool.map(batch,range(int(sys.argv[1]),int(sys.argv[2]))))
    save('pair140_'+sys.argv[1],dict(times=M,rows=rows))
    for m,col in zip(M,list(zip(*rows))[1:]):
        print(m,[sum(x[0]>=t for x in col)for t in (215,220,225,230,240,249)],Counter(x[2] for x in col).most_common(3))
