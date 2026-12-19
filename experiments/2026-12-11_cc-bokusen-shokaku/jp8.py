from opt8 import *
def jp(x,c,k,a,d,f='right',m=36.3,i=1.25):
    p=plan(i,c,m,30.5,f)
    e=p['events']
    e[7]['pos'][0]=x
    if k:e.append(skill(k,KAL))
    if a:
        n=E if a<0 else ASC
        e.extend([ret(abs(a)-.2,INES),dep(abs(a),n,*d,'up')])
        if n==ASC:e.append(skill(a+5.1,n,2))
        else:e.append(skill(abs(a)+21.1,n,2))
    e.sort(key=lambda r:r['t'])
    return p
def score(v):
    b=run(jp(*v),end=95)
    return (round(b.t,2),b.kills,len(b.deaths),v,b.errors[:1],b.leaks[:1])
if __name__=='__main__':
    with ProcessPoolExecutor(6)as pool:
        g=itertools.product([5],[34.6,34.75,34.9],[41.6,49,54],[-44,-46,-48,45,47],[(4,0),(6,0),(5,3),(6,1),(3,1)])
        rows=list(pool.map(score,g,chunksize=3))
        print(sorted([r for r in rows if not r[4]],reverse=True)[:4])
        print(Counter((r[0],r[1])for r in rows).most_common(10))



