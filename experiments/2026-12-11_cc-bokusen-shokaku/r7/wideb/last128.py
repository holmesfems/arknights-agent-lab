from fork119 import *
A=read('double127')
def build(pos,face,man,mag=259):
    return edit(A,{262.15:dict(pos=list(pos),facing=face),262.7:man,259:mag})
def batch(pos):
    g=snap(A,258.9)
    rows=[]
    for m in (259,260,261,262,263.5,265):
        for face in ('right','left','down','up'):
            h=test(g,build(pos,face,263,m),262.6)
            if h.errors or h.leaks:continue
            j=freeze(h)
            for t in (262.6,263,264,265,266,267,268,269,270):
                args=[pos,face,t,m]
                b=test(j,build(*args),340)
                rows.append([args,result(b),[(i,round(e['hp'])) for i,e in b.enemies.items() if i<57]])
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(7,1),(7,2),(5,0),(8,0),(7,3),(9,3),(7,0),(9,4),(9,5)]),[])
    save('last128',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:-x[1][0])[:2])
