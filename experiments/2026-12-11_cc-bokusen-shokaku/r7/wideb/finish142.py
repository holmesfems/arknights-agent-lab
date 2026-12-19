from fork119 import *
A=read('mag140')
def build(t,u,d):
    return edit(A,{293.72:t,297.84:stone(u,d,0)})
def batch(d):
    g=snap(A,288)
    out=[]
    for t in (288.5,289,290,291,292,293,293.72,294.5):
        b=test(g,build(t,300,d),t+4)
        if b.errors or b.leaks:continue
        k=freeze(b)
        for u in [295.5,296,296.5,297,297.5,297.84,298.3,298.8,299.3]:
            if u<t+4:continue
            b=test(k,build(t,u,d),325)
            if not b.errors:out.append([[t,u,d],result(b)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:rows=sum(pool.map(batch,[2,3,5,6,7,8]),[])
    save('finish142',rows)
    print(len(rows),sorted(rows,key=lambda r:(-r[1][1],-r[1][0]))[:3])
