"""Compare two timings for the second SilverAsh, and trace coin outcomes."""
from test19 import *
class Short(Gates):
    reach=.1
    gates=(0,6)
class Long(Short):
    gates=(12,6)
class Middle(Short):
    gates=(6,6)
class Wide(Gates):
    reach=.25
    gates=(0,6)
def paired(*,early=True,t1=53.02,t2=152.42,tx=None,drop=None,bring=None,
           et=140.58,er=161.71,kt=105.48,kt3=170.02,c4=172.33,catpos=(7,3),
           cut=False,iv=77.49,asc=129.46,exit2=185.28,ct=(9,3),
           co=188.69,ip=188.72,ac=200.84,bagout=136.36,leave=144.93,**kw):
    if not early:
        t1=61.07;t2=159.34;tx=149.83
    p=form19(tx=tx,bind=er,kt=kt,kt3=kt3,cat4=c4,catpos=catpos,until=exit2,stop=co,
             new_ash=t2,ip=ip,ac=ac,center=ct,a=asc,bagout=bagout,
             **dict(dict(flag=bagout+.006,flagcast=bagout+.115),**kw))
    e=p['events']
    for v in e:
        n=v.get('name')
        t=v['t']
        op=v['op']
        if n==ASH and op=='retreat' and t<100:v['t']=t1
        if n==ASC and t<98:v['t']=t1+(.01 if op=='deploy' else 5.06)
        if n==INES and 50<t<98:v['t']=iv
        if n==M and op=='retreat'and t>100:v['t']=leave
        if n==MANTRA and op=='retreat':v['t']=min(139.46,et)
        if n==E and op=='deploy':v['t']=et
        if n==T and op=='retreat'and t>100:v['t']=t2-.01
        if v.get('value')=='Knife' and 90<t<100:v['t']=98.15
        if v.get('value')=='Cat'and 60<t<90:v['t']=77.38
    if cut:e.append(dev(47,'Knife',0,0))
    if drop:e.append(dev(drop,'Knife',0,0))
    if bring:e.append(dev(bring,'Fortune',1,0))
    e.sort(key=lambda v:v['t'])
    return p
def log20(b):
    keys={'coin','hit','shield','miss','aim','coin_miss','death'}
    events=[(round(l['t'],3),l['event'],l.get('source',l.get('id')),l.get('target',l.get('name')))for l in b.log
              if l['event'] in keys and (l.get('source',l.get('id')) in (31,40,41)or
                 l.get('target',l.get('name')) in (ASC,battle.CENTER,CLOSURE) and l['t']>50)]
    print(events[:32])
def score20(b):
    return (round(b.t,2),b.kills,b.dp,[(x['reason'],x['action'].get('name'))for x in b.errors],b.deaths,b.leaks,intervals(b))
if __name__=='__main__':
    for a in (False,True):
        for m in (Short,Middle,Long,Wide,Body):
            b=sim16(paired(early=a),0,237,m)
            print(m.__name__,score20(b),flush=True)
            print([(x['action']['t'],x['before']['dp'])for x in b.actions if x['action']['t']>90][-5:])
