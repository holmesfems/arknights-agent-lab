from fork119 import *
A=read('closure129')
def build(t,m,d,c=281.75):
    return edit(A,{264:m,281.75:c},[dict(t=t,op='device',pos=list(d),value='Drone',cost=3)])
def batch(d):
    g=snap(A,263.31)
    rows=[]
    for m in (263.6,264,265,266,268,270,272,273,274,275,276,277,278,279,280):
        for t in (263.4,267,271,275,279.3,280.4):
            if t>m and t<m+15:continue
            args=[t,m,d]
            b=test(g,build(*args),320)
            if not b.errors:rows.append([args,result(b)])
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(x,y) for x in range(2,9) for y in range(2)]),[])
    save('lock131',rows)
    print(Counter(r[1][2] for r in rows),sorted(rows,key=lambda r:-r[1][0])[:5])
