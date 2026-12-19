"""Calibrate the crowded pre-140 s window and measure survival to the next print."""
from coins22 import *
def plan23(*,slot=2,c3=124.10,m2=128.85,b3=129.12,a2=129.46,hold=138.23,kt=105.48,
           c4=172.33,four=(7,3),ee=None,early=True,dc=188.69,end3=139.46,ash2=151.17,
           ic=200.79,bt=123.3,late=None,**kw):
    t=ee or round(hold+4.32,2)
    p=run21(**dict(dict(early=early,silver=ash2,hold=hold,et=t,bind=t+21.26,leave=hold+8.45,
             kt=kt,c4=c4,catpos=four,m=m2,bagcast=b3,asc=a2,cat=c3,
             bag=bt,co=dc,ip=dc+.01,ac=ic),**kw))
    for v in p['events']:
        if v.get('name')==MANTRA and v['op']=='retreat':v['t']=end3
        if late and v.get('name')==KAL and v['t']>155:v['t']=late
    p['events'].sort(key=lambda v:v['t'])
    return equip(p,slot)
def outcome23(b,k):
    dead={r['name']:round(r['t'],3)for r in b.deaths}
    kills={l['id']:l['t']for l in b.log if l['event']=='kill'and l['id']<57}
    hp=[(i,round(b.enemies[i]['hp']))for i in (18,19,26,30,34)if i in b.enemies]
    return dict(v=k,t=round(b.t,2),k=b.kills,d=dead,e=[(v['action'].get('name'),v['reason'])for v in b.errors],
                leak=[(r['id'],round(r['hp']))for r in b.leaks[:1]],hp=hp,
                shields=[(l['source'],l['name'])for l in b.log if l['event']=='shield_source' and l['t']>100],
                early=sum(v<=141 for v in kills.values()),birds=sum(kills.get(i,200)<141 for i in (20,21,23)),
                kills=[v for v in kills if v in (18,19,26,30,34)])
def unpack23(k):
    slot,ct,mt,delay,hold,kt=k[:6]
    return dict(slot=slot,c3=ct,m2=mt,a2=mt+delay,hold=hold,kt=kt,b3=129.12 if mt<132 else 128.27)
def evaluate23(k,model=OnPrint,seed=0):
    return outcome23(sim16(plan23(**unpack23(k)),seed,227,model),k)
def rank23(r):
    return (not r['e'],r['birds'],sum(r['d'].get(n,999)>200 for n in(ASC,KAL,TRAG,E)),r['t'],r['k'])
if __name__=='__main__':
    jobs=list(product((2,3),(124.1,124.91,125.6,126.3),(128.85,130.5,131.34,132.37,133.48,134.07),
         (.61,1.64,2.44),(136.36,138.23),(105.48,106.1)))
    jobs=[k for k in jobs if k[2]+k[3]+.1<k[4]]
    random.Random(900).shuffle(jobs)
    with ProcessPoolExecutor(6)as ex:
        rows=[]
        for x in ex.map(evaluate23,jobs,chunksize=3):
            rows.append(x)
            if len(rows)%100==0:save('v8_sweep23',rows)
    save('v8_sweep23',rows)
    print(len(rows),Counter(r['birds']for r in rows))
    for slot,hold in product((2,3),(136.36,138.23)):
        sub=[r for r in rows if r['v'][0]==slot and r['v'][4]==hold and r['birds']==3]
        if sub:print(slot,hold,len(sub),max(sub,key=rank23))
