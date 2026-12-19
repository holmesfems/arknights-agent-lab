from fork119 import *
A=read('clean121')
def build(d,m,s,u=200.45):
    drone=dict(P['events'][56],pos=list(d),t=u)
    return edit(A,{209:m,214:dict(pos=list(s)),218.65:None},[drone] if d else [])
def batch(d):
    g=snap(A,199.5)
    out=[]
    for u in (199.6,200.45,208.9):
        for m in (209,211,213,215):
            q=build(d,m,(7,0),u)
            b=test(g,q,213.9)
            if b.errors or b.leaks:
                out.append([[d,m,[],u],result(b)]);continue
            j=freeze(b)
            for s in ((7,0),(5,0),(3,0),(9,5),(6,0),(4,3),(3,2)):
                h=test(j,build(d,m,s,u),260)
                out.append([[d,m,s,u],result(h)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(),(5,0),(6,0),(7,0),(3,0),(7,1),(6,1),(3,1),(8,0)]),[])
    save('fish122',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:4])
