from fork119 import *
def plan(pos,mag,reset,ines):
    return edit(P,{48.12:dict(pos=list(pos)),75.96:mag,81.56:ines},[dict(P['events'][10],t=62.5)] if reset else [])
def batch(job):
    pos,reset=job
    out=[]
    p=plan(pos,75.96,reset,81.56)
    b=step(Sim(p,False),73)
    if b.errors:return [[job,result(b)]]
    g=freeze(b)
    for mag in (75.96,76.6,77.6,78.6,79.6,80.6,82,84,86,89,92,95,98,101):
        for ines in (81.56,78.8):
            q=plan(pos,mag,reset,ines)
            h=test(g,q,162)
            out.append([[pos,mag,reset,ines],result(h)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        rows=sum(pool.map(batch,[(p,r) for p in ((7,2),(7,1),(7,3),(6,2),(6,3),(6,1),(5,2),(8,2),(5,3),(8,1)) for r in (0,1)]),[])
    save('open119',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:5])
