"""Re-estimate waves 6-8 after correcting the direction, retaining legal
cooldowns between casts, and test late skill dates from the video."""
from swipe54 import *
def presets55():
    keys=[(v['v'][1],float(v['v'][0].split('/')[1]),190.34)for v in read51('swipe54') if v['t']>=248 and v['v'][0][0]=='3']
    keys+=[(v['v'][1],0.03,195.95)for v in read51('face53') if v['t']>=248 and v['v'][0]=='left']
    return keys
def p55(src,*,k=241.64,m=254.95,s=255.4,c6=266.14,q=(7,2),et=None,cat=(3,1),c7=None,at=298.95,ash=307.4,sa=(2,0,'right'),a5=None,k5=None,**kw):
    seed,delay,ac=src
    pre=dict(exit=188.8,k=k,mm=m,s=s,c6=c6,dest=q)
    et1=161.83+delay
    if k5 is None:k5=max(302.1,k+64.67)
    if et is None:et=et1+111.04
    if a5 is None:a5=max(310.78,s+55.39)
    if c7 is None:c7=max(310.25,c6+44.11)
    p=ref52(pre,at=at,ash=ash,sa=sa,eb=et,cat=cat,c7=c7,k5=k5,a5=a5,et=et1,asc3=ac,**kw)
    return orient53(p)
def work55(src):
    rows=[]
    seed=src[0]
    a=sim16(p55(src),seed,233,Corner27)
    if not alive51(a):return []
    for k in [234.98,238.54,241.64,244.9]:
        b=fork34(a,p55(src,k=k),252)
        if not alive51(b):continue
        for m,s in [(254.95,255.4),(256.77,259.68),(258.71,265.92),(254.95,263.11),(261.39,267.5)]:
            cfg=dict(src=src,k=k,m=m,s=s)
            c=fork34(b,p55(**cfg),262)
            if not alive51(c):continue
            for ct,xy in [(263.52,(7,2)),(265.26,(7,2)),(265.26,(7,3)),(264.8,(6,0)),(267.61,(7,2))]:
                opt=dict(cfg,c6=ct,q=xy)
                d=fork34(c,p55(**opt),294)
                if not alive51(d) or TRAG not in d.units:
                    rows.append(stat51(d,opt));continue
                z=fork34(d,p55(**opt),390)
                rows.append(stat51(z,opt))
    return rows
def rank55(r):return r.get('clear'),not r['err'],r['t'],r['k'],-len(r['dead'])
def brief55(rows):
    print(len(rows),sum(r['clear'] for r in rows),Counter((int(r['t']//10),r['err'][0]['reason'] if r['err']else r['leak'][0][0] if r['leak']else '-') for r in rows).most_common(14))
    if rows:print(max(rows,key=rank55))
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(6)as ex:
        for group in ex.map(work55,presets55()):
            rows+=group
            if rows:save('v8_late55',rows)
    brief55(rows)
