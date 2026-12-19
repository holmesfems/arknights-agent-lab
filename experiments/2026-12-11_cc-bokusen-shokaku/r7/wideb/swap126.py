from fork119 import *
A=read('clean125')
def build(a,b,c,q,first=(3,0),second=(6,0),tr=245):
    return edit(A,{162:dict(t=a-18.15),180.7:a,199.6:dict(t=b,pos=list(first)),217.75:dict(t=c,pos=list(second)) if c else None,236.8:dict(t=q,pos=[7,2]),244.65:tr})
def batch(a):
    g=snap(A,160)
    out=[]
    for b in (a+18.1,199.6,201,208.9,210,212,213,214,215,216):
        for x,y in (((3,0),(6,0)),((6,0),(3,0)),((3,1),(6,0)),((3,0),(6,1))):
            for c in ([None,b+18.1] if b<199 else [None]):
                q=(c or b)+18.1
                args=[a,b,c,q,x,y]
                p=build(*args)
                h=test(g,p,285)
                out.append([args,result(h),[(x['id'],round(x['t'],2),x['target']) for x in h.log if x['event']=='coin' and x['t']>240]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[179.1,179.5,179.8,180,180.2,180.4,180.7]),[])
    save('swap126',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:2])
