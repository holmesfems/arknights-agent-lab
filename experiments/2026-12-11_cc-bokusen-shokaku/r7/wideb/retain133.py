from fork119 import *
A=read('retain133')
def build(t,u,x,y,d):
    return edit(A,{231.2:t,236.3:stone(u,x,y),240.4:None,234.49999999999997:dict(pos=list(d))},[stone(252,9,3)])
def batch(d):
    g=snap(A,231)
    out=[]
    for t in (231.1,231.6,232,232.4,232.8,233.2,233.6):
        b=test(g,build(t,238,3,0,d),t+4)
        if b.errors or b.leaks:continue
        k=freeze(b)
        for u in [t+4.05,t+4.5,t+5,t+5.5,t+6,t+7,t+8]:
            for x,y in ((3,0),(5,0),(6,0),(3,3),(7,0)):
                a=[t,u,x,y,d]
                b=test(k,build(*a),267)
                if b.t>=245:out.append([a,result(b)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(8,2),(7,2),(7,3),(8,3),(6,2),(7,1)]),[])
    save('retain133scan',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:3])
