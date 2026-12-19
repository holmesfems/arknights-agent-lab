"""Align with ref frames 13005 and 14200. Keep Ascalon and use late Ines
then SilverAsh (2,0) to cover the westbound lane. Retime Ethan swings."""
from cross51 import *
def ref52(pre=best48,*,at=298.92,ash=307.34,sa=(2,0,'right'),eb=273.15,cat=(3,1),c7=None,k5=None,a5=None,second=0,**kw):
    if k5 is None:k5=max(pre['k']+62.2,302.1)
    if a5 is None:a5=max(311.9,pre['s']+55.55)
    if c7 is None:c7=max(pre['c6']+44.2,310.5)
    p=cross51(pre,at=at,ash=ash,sa=sa,eb=eb,k5=k5,a5=a5,seventh=cat,c7=c7,**kw)
    if second:p['events'].append(skill(second,KAL,2))
    p['events'].sort(key=lambda v:v['t'])
    return p
def run52(param):
    seed,pre=param
    a=sim16(ref52(pre),seed,272,Corner27)
    rows=[]
    if not alive51(a):return []
    for et in [272.86,273.72,274.42,275.18,276.82,278.54,280.26,281.87,283.11]:
        opt=dict(pre=pre,eb=et)
        b=fork34(a,ref52(**opt),289)
        if not alive51(b)or TRAG not in b.units:
            rows.append(stat51(b,(seed,opt)));continue
        for t in (289.68,293.77,295.11,297.67,298.95):
            n=dict(opt,at=t)
            c=fork34(b,ref52(**n),302)
            if not alive51(c)or INES not in c.units or TRAG not in c.units:
                rows.append(stat51(c,(seed,n)));continue
            for az in (302.85,305.34,307.44,309.68):
                x=dict(n,ash=az)
                d=fork34(c,ref52(**x),310)
                if not alive51(d) or TRAG not in d.units:
                    rows.append(stat51(d,(seed,x)));continue
                for cat in ((3,1),(3,0),(6,0)):
                    y=dict(x,cat=cat)
                    e=fork34(d,ref52(**y),390)
                    rows.append(stat51(e,(seed,y)))
    return rows
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(6) as ex:
        for group in ex.map(run52,cases51()):
            rows+=group
            if rows:save('v8_ref52',rows)
    brief51(rows)
