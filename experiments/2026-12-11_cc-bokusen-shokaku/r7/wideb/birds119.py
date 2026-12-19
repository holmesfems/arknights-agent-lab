from fork119 import *
from cage119 import plan
def chart(f,skip,last,mt=137.5):
    return edit(plan(f,75.96,94.9,0),{139.8:last,137.5:mt,skip:None})
def batch(f):
    g=snap(plan(f,75.96,94.9,0),113)
    out=[]
    for skip in (114.75,120.55,126.35,131,135.4,139.8):
        for last in ([139.8] if skip==139.8 else [139.5,139.8,140,140.5,141]):
            for mt in (133,137.5,141.8,144):
                q=chart(f,skip,last,mt)
                b=test(g,q,201)
                out.append([[f,skip,last,mt],result(b)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[33.6,33.8,34,34.2,34.5,35]),[])
    save('birds119',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:5])
