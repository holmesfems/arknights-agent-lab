from fork119 import *
A=read('late134')
def build(d,v,t,u,x):
    return edit(A,{269:t,273.12:t+4.1,277.24:u,281.36:u+4.1,293.72:x,297.84:x+4.12},[stone(v,*d)] if d else [])
def batch(job):
    d,v=job
    b=step(Sim(build(d,v,269,277.24,293.72),False),263.4)
    if b.errors or b.leaks or result(b)[3]:return []
    g=freeze(b)
    out=[]
    for t in (263.5,264.5,265.5,266.5,267.5,268.5,269,269.5,270,270.5,271,271.5,272):
        q=build(d,v,t,t+8.17,293.72)
        h=test(g,q,t+8.12)
        if h.errors or h.leaks:continue
        j=freeze(h)
        for delta in [8.15,8.65,9.15,9.65,10.15,11.15,12.15]:
            u=t+delta
            b=test(j,build(d,v,t,u,293.72),289)
            if b.errors or b.leaks:continue
            k=freeze(b)
            for x in (289.5,291,292,293.72,294.7):
                a=[d,v,t,u,x]
                h=test(k,build(*a),322)
                if h.t>=296 and not h.errors:out.append([a,result(h)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(batch,[(d,259)for d in [(7,i)for i in range(1,6)]+[(8,5),(8,3),None]]),[])
    save('cross135',rows)
    print(len(rows),sorted(rows,key=lambda r:(-r[1][1],-r[1][0]))[:3])
