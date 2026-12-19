from fork119 import *
A=read('fifty128')
def build(m,mag,t,face,pos=3,ret=279):
    add=[dict(t=ret,op='retreat',name='マゼラン'),dict(t=ret+.2,op='deploy',name='バグパイプ',pos=[pos,0],facing='right' if pos==3 else 'left')] if pos else []
    return edit(A,{263:m,263.5:mag,262.15:dict(t=t,facing=face)},add)
def batch(t):
    g=snap(A,261.9)
    out=[]
    for face in ('left','right'):
        for mag in (261.95,262.5,263,263.5,264,264.5,265,265.5,266):
            for m in (262.6,262.8,263,263.2,263.4,263.6,263.8,264,264.2):
                h=test(g,build(m,mag,t,face,0),278.9)
                if h.errors or h.leaks:continue
                j=freeze(h)
                for pos in (3,5,0):
                    args=[m,mag,t,face,pos]
                    b=test(j,build(*args),350)
                    out.append([args,result(b),round(b.leaks[0]['hp']) if b.leaks else None])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[261.95,262.15,262.35,262.55]),[])
    save('finish128',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:(-x[1][1],-x[1][0]))[:2])
