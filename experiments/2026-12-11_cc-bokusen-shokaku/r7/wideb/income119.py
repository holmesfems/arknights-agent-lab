from cage119 import *
def build(f,i,m,c=104.92):
    return edit(plan(f,75.96,94.9,0),{81.56:i,85.87:m,104.92:c,152.4:151.5,154.15:None},[P['events'][44]])
def batch(f):
    g=snap(plan(f,75.96,94.9,0),77)
    out=[]
    for i in [78+x*.25 for x in range(23)]:
        for m in (85.4,85.87,86.35,86.85):
            p=build(f,i,m)
            h=test(g,p,104.85)
            if h.errors or h.deaths and result(h)[3] or h.leaks:continue
            j=freeze(h)
            for c in (104.92,105.44,106.32,107.35,108.35):
                b=test(j,build(f,i,m,c),205)
                out.append([[f,i,m,c],result(b)])
                if not b.errors or b.errors[0]['reason']!='insufficient DP':break
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[33.6,33.8,34.2,34.5]),[])
    save('income119',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:5])
