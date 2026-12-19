from fork119 import *
A=read('base121')
def build(first,second,mag,ines,man=182.5,tr=174.5):
    return edit(A,{162:dict(pos=list(first)),180.7:dict(pos=list(second)),202.5:mag,186.5:ines,199.3:round(ines+12.8,4),182.5:man,174.5:tr})
def batch(first):
    g=snap(A,162)
    out=[]
    for second in ((7,2),(7,1),(6,1),(8,1),(6,2),(7,0),(8,2)):
        if second==first:continue
        p=build(first,second,202.5,186.5)
        h=test(g,p,185.8)
        if h.errors or h.leaks:continue
        j=freeze(h)
        for ines in (186.3,186.5,187,187.5,188):
            for mag in (200,202.5,205,207.5,209,211,213):
                q=build(first,second,mag,ines)
                b=test(j,q,246)
                out.append([[first,second,mag,ines],result(b),[(x['id'],round(x['t'],2),x['target']) for x in b.log if x['event']=='coin']])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool:
        rows=sum(pool.map(batch,[(7,0),(7,1),(7,2),(8,1),(6,1),(6,0),(8,0),(8,2)]),[])
    save('coins121',rows)
    print(Counter(x[1][2] for x in rows),sorted([x for x in rows if not x[1][3]],key=lambda x:-x[1][0])[:2])
