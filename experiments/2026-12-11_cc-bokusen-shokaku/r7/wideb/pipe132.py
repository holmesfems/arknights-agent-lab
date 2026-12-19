from lock131 import *
def pipe(p,t,x,f,y=0):
    return edit(p,{},[dict(t=t,op='deploy',name='バグパイプ',pos=[x,y],facing=f),dict(t=t+3.1,op='skill',name='バグパイプ',slot=3)])
def work(m):
    p=build(263.4,m,(3,0))
    g=snap(p,281.6)
    out=[]
    for t in (282,283.5,284.5,285.2,286.1,287.3,288.2,289,290,291,292,293):
        for x,f in [(4,'right'),(4,'left'),(5,'left'),(6,'left'),(5,'right'),(2,'right')]:
            b=test(g,pipe(p,t,x,f),324)
            if not b.errors:out.append([[m,t,x,f],result(b)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(work,[276,276.5,277,277.5,278,279,280,281]),[])
    save('pipe132',rows)
    print(Counter(x[1][2] for x in rows),sorted(rows,key=lambda x:(-x[1][1],-x[1][0]))[:6])
