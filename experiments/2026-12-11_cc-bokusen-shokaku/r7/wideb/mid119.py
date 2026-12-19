from birds119 import *
def build(f,skip,pos,t,mag):
    p=chart(f,skip,t,mag)
    return edit(p,{t:dict(pos=list(pos)),152.4:151.5,154.15:None},[P['events'][44]])
def batch(f):
    g=snap(plan(f,75.96,94.9,0),113)
    out=[]
    for skip in (114.75,120.55,126.35,131,135.4):
        q=build(f,skip,(9,4),139.8,137.5)
        h=test(g,q,136)
        if h.errors or h.leaks:continue
        j=freeze(h)
        for pos in ((9,3),(9,4),(9,5)):
            for t in (139.55,139.8,140.4):
                for mag in (136,137.5,139,142):
                    b=test(j,build(f,skip,pos,t,mag),210)
                    out.append([[f,skip,pos,t,mag],result(b)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[33.6,33.8,34.1,34.6]),[])
    save('mid119',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:5])
