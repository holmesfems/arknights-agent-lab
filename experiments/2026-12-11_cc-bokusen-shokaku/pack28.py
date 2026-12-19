"""Try to reproduce the original late four-target lure and the next upper lure."""
from hold27 import *
def plan28(*,ct=127.79,kt=105.48,b3=128.08,m=133.17,a=134.81,
           hold=136.36,four=(7,0),c4=172.33,**kw):
    return plan27(**dict(dict(unit=3,kt=kt,cc=ct,b3=b3,m=m,a=a,hold=hold,four=four,c4=c4,
          ic=196.22),**kw))
def pack28(v):
    kt,ct,b3,m,g,y,seed=v
    p=plan28(kt=kt,ct=ct,b3=b3,m=m,a=m+1.64,hold=g,four=(7,y))
    b=sim16(p,seed,242,Corner27)
    o=outcome23(b,v)
    o.update(six=sum(l['event']=='kill' and l['t']<142 and l['id']in(20,21,23,24,25,29) for l in b.log),
       cat=[round(l['t'],2) for l in b.log if l['event']=='trigger_cat'and l['t']>155],
       hold=[(l['id'],round(l['t'],2))for l in b.log if l['event']=='block'and l['name']==BAG and l['t']>113])
    return o
def rank28(r):
    return not r['e'],r['six'],sum(r['d'].get(n,999)>225 for n in (ASC,KAL,TRAG,E)), r['t'],r['k']
if __name__=='__main__':
    jobs=list(product((104.7,105.48,106.27,106.88),(127.42,127.83),(128.06,128.95),
            (132.58,133.17),(136.36,138.23),(0,3),range(4)))
    random.Random(28).shuffle(jobs)
    rows=[]
    with ProcessPoolExecutor(6)as pool:
        for r in pool.map(pack28,jobs,chunksize=2):
            rows.append(r)
            if not len(rows)%100:save('v8_pack28',rows)
    save('v8_pack28',rows)
    print(len(rows),Counter(l['six'] for l in rows), Counter(int(l['t']//10) for l in rows))
    for y in (0,3):print(max((l for l in rows if l['v'][5]==y),key=rank28))
