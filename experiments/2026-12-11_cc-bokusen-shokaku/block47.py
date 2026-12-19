"""Hold the exit with Texas before the last courier. Compare retiring
Ascalon or Mantra, buying time for Ines, move #55's bind relative to turns."""
from ines46 import *
def p47(*,swap=277.28,cast=279.5,exitT=281.8,block=ASC,eb=273.34,eg=328.86,
        after=295.28,io=(3,0,'right'),sa=(6,1,'left'),k5=304.34,**kw):
    p=p46(initial=block,at=exitT+.04,ash=after,io=io,sa=sa,k5=k5,e4=eg,i7=exitT+32.8,**kw)
    a=p['events']
    for x in a:
        if x.get('name')==E and 270<x['t']<279:x['t']=eb
        if x['op']=='retreat' and x.get('name')==block and x['t']>275:x['t']=swap
    a.extend([dep(swap+.04,T,3,0),skill(cast,T,2),ret(exitT,T)])
    a.sort(key=lambda v:v['t'])
    return p
def trial47(job):
    seed,exit=job
    rows=[]
    p=p47(exit=exit)
    a=sim16(p,seed,262,Corner27)
    if a.errors or a.leaks:return []
    for t,xy in [(265.32,(7,2)),(268.01,(7,2)),(266,(7,3)),(263.56,(7,2)),(266,(6,3))]:
        cfg=dict(exit=exit,c6=t,dest=xy)
        b=fork34(a,p47(**cfg),272)
        if b.leaks or b.errors:continue
        for eb in (272.85,275.07):
            for block in [ASC,MANTRA]:
                for swap,cast,xT in [(277.28,279.57,281.77),(278.52,280.91,283.55),(280.01,282.28,284.51)]:
                    v=dict(cfg,eb=eb,eg=eb+55.4,swap=swap,cast=cast,exitT=xT,block=block)
                    q=p47(**v)
                    c=fork34(b,q,345)
                    rows.append(stat36(c,(seed,v)))
    return rows
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(6)as pool:
        for out in pool.map(trial47,seeds46()):
            rows+=out;save('v8_block47',rows)
    report38(rows)
