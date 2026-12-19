from fork119 import *
def plan(pos,t,kind,knife=105.4):
    a=P['events']
    return edit(P,{104.92:None,108.5:None},[a[28],dict(a[29],t=knife),dict(a[30+kind],pos=list(pos),t=t),a[31-kind]])
def batch(job):
    kind,pos=job
    g=snap(P,89.51)
    out=[]
    for t in (89.6,90.1,91,92,93,94,95,96,97,98,99,100,101,102,102.8,103.2):
        q=plan(pos,t,kind,109.5)
        b=test(g,q,122)
        out.append([[pos,t,kind],result(b)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        rows=sum(pool.map(batch,[(k,(x,y)) for k in (0,1) for x in range(4,9) for y in range(4)]),[])
    save('guard119',rows)
    print(Counter(x[1][2] for x in rows),sorted([x for x in rows if not x[1][3]],key=lambda x:-x[1][0])[:6])
