"""Restore the fortune while Bagpipe is deployed, before the thieves pass.
Explore timing of Kal'tsit and Ascalon against Wangcai at the upper exit."""
from branch34 import *
def more36(p,e3=272.91,a5=0,cat7=None,**kw):
    if e3:p['events'].append(skill(e3,E,2))
    if a5:p['events'].append(skill(a5,ASC,2))
    if cat7:p['events'].append(dev(cat7[0],'Cat',*cat7[1:]))
    p['events'].sort(key=lambda v:v['t'])
    return p
def p36(v=v34,k=234.32,ms=253.2,a=267.69,t=246.61,c6=265.32,six=(7,0),**kw):
    return more36(p32(v,**dict(variants[2],return_at=t,ms=ms,as4=a,k4=k,c6=c6,six=six)),**kw)
def stat36(b,v):
    return dict(v=v,t=round(b.t,2),k=b.kills,err=b.errors[:1],
       dead=[(l['name'],round(l['t'],2))for l in b.deaths],leak=[(l['id'],l['hp'])for l in b.leaks],
       remaining={i:round(e['hp'])for i,e in b.enemies.items()if i<57 and e['pos'][0]<4.5})
def calc36(k):
    a=sim16(p36(k=k),5,233,Corner27)
    r=[]
    for kt in (k,k+.64):
        x=fork34(a,p36(k=kt),249)
        if x.errors or x.leaks:
            r.append(stat36(x,(kt,)));continue
        for m,s in product((253.2,254.95,256.73,258.33),(251.5,256.7,262.2,267.69)):
            v=(kt,m,s)
            b=fork34(x,p36(v34,*v),314)
            r.append(stat36(b,v))
    return r
def rank36(r):return not r['err'],r['t'],r['k'],-sum(l[1]for l in r['leak'])
if __name__=='__main__':
    with ProcessPoolExecutor(6)as pool:rows=[q for qs in pool.map(calc36,[234.32,235.65,237,238.3,239.66,241.,242.33,243.65,245.,246.31,247.66,248.25])for q in qs]
    save('v8_clock36',rows)
    print(len(rows),Counter(int(r['t']//5)*5 for r in rows))
    for r in sorted(rows,key=rank36,reverse=True)[:4]:print(r)
