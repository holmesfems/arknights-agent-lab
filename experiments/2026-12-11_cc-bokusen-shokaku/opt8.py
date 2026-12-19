from lure8 import *
from concurrent.futures import ProcessPoolExecutor
def plan(i,c,m=36.2,k=0,f='right',a=0):
    p=ref() if not k else adapted()
    e=p['events']
    e[4]['t']=i-.16
    e[5]['t']=i
    if k:
        e[11]['facing']='up'
        if k<28:
            e[12]['pos']=[0,0]
            e=e[:13]+[ret(20,M)]
        else:e=e[:15]
        p['events']=e+[dep(k,KAL,4,1,f),ret(k+.2,CLOSURE),dep(k+.4,MANTRA,6,2),dev(c,'Cat',9,3),skill(m,MANTRA),skill(38.5,INES,2)]
        if a:p['events'].append(skill(a,KAL))
    else:
        e[18]['t']=c
        e[19]['t']=m
    return p
def test8(x):
    b=run(plan(*x),end=65)
    return (round(b.t,2),b.kills,sorted(set(range(3))-set(b.enemies)),b.dp,[n['name'] for n in b.deaths],x)
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        for g in [itertools.product([.63,.73,.83,.93,1.03,1.13,1.23,1.33], [33.9,34.17,34.27,34.33,34.55]),itertools.product([1.15,1.25,1.35],[34.33,34.65,35.1],[36.3],[21,23,25,27,30.5],['left','right'])]:
            rows=list(pool.map(test8,g,chunksize=3))
            print(sorted(rows,reverse=True)[:5],sorted(rows,key=lambda r:(len(r[2]),r[1]),reverse=True)[:3])
            print(Counter((r[0],r[1])for r in rows).most_common(10))
