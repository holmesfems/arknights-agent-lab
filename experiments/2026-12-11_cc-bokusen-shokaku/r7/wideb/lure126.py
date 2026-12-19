from fork119 import *
A=read('clean125')
def build(t,p,r,tr):
    return edit(A,{217.75:None,236.8:dict(t=t,pos=list(p)),244.65:tr,259:r,304.5:max(304.5,r+45.2)})
def batch(p):
    g=snap(A,217.6)
    out=[]
    for t in (217.8,218.7,221,223,225,227.2,229,230,231,232.3,233,234):
        h=test(g,build(t,p,259,245),244.5)
        if h.errors or h.leaks:
            out.append([[t,p,259,245],result(h),[]]);continue
        j=freeze(h)
        for tr in (244.65,244.9,245,245.15):
            q=build(t,p,259,tr)
            b=test(j,q,290)
            out.append([[t,p,259,tr],result(b),[(x['id'],round(x['t'],2),x['target']) for x in b.log if x['event']=='coin']])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(7,0),(7,1),(7,2),(8,1),(6,1),(6,0),(8,0),(8,2),(5,0)]),[])
    save('lure126',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:2])
