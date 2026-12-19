from fork119 import *
def plan(f,mag,man,reset):
    return edit(P,{33.25:f,103.39:round(f+70.2,3),75.96:mag,94.9:man},[dict(P['events'][10],t=62.5)] if reset else [])
def batch(f):
    out=[]
    for reset in (0,1):
        p=plan(f,75.96,94.9,reset)
        b=step(Sim(p,False),75)
        if b.errors or b.leaks:
            out.append([[f,0,0,reset],result(b)]);continue
        g=freeze(b)
        for mag in (75.96,76.8,77.5,79.5,82.5):
            q=plan(f,mag,94.9,reset)
            h=test(g,q,94.89)
            if h.errors or h.leaks:
                out.append([[f,mag,0,reset],result(h)]);continue
            j=freeze(h)
            for man in (94.9,95.5,96.5,98):
                a=test(j,plan(f,mag,man,reset),160)
                out.append([[f,mag,man,reset],result(a)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[x/10 for x in range(280,356,2)]),[])
    save('cage119',rows)
    print(Counter(x[1][2] for x in rows),sorted([x for x in rows if not x[1][3]],key=lambda x:-x[1][0])[:6])
