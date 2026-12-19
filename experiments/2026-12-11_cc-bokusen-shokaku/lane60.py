"""Follow V8JP45a-e. Test timing without a fifth print knife, after
matching the first Kal'tsit shot and the side of Bagpipe's block."""
from contact58 import *
class Road60(Pulse58):
    def remove(self,n,why):
        super().remove(n,why)
        if n==ASH and not self.video:
            self.ready[n]=round(self.t+97.58,2)
def lane60(*,iv=75.11,iv4=108.92,mode=0,c5=216.16,cv=(9,4),i6=223.03,
          e2=217.31,turn=190.43,tx3=158.94,late=None,after=231.35,**kw):
    p=plan58(**dict(dict(hold=True,iv=iv,iv4=iv4,neo=132.58,bp=128.65,tx3=tx3,cat4=172.01,
                kt3=171.12,ac=turn,eta=161.69),**kw))
    for v in p['events']:
        t=v['t'];n=v.get('name')
        if n==T and v['op']=='retreat'and 153<t<160:v['t']=156.66
        if v.get('value')=='Cat' and 212<t<217:v.update(t=c5,pos=list(cv))
        if n==E and 212<t<225:v['t']=e2
        if n==INES and 216<t<227:v['t']=i6
        if v.get('value')=='Knife'and 230<t<234:v['t']=after
        if n==KAL and 300<t<310:v['t']=max(t,306.5)
        if n==E and 270<t<282:v['t']=max(t,e2+55.53)
        if n==E and t>322:v['t']=max(t,e2+111.06)
    if mode!=3:
        p['events']=[v for v in p['events'] if not(v.get('value')in ('Knife','Fortune')and 155<v['t']<230)]
    if mode in (1,2):
        p['events'].append(dev(209.37,'Knife',0,5))
        if mode==2:p['events'].append(dev(219.24,'Fortune',2,0))
    if mode==1:
        p['events']=[v for v in p['events']if not(v.get('value')=='Knife'and 228<v['t']<238)]
    if late:
        for v in p['events']:
            if v.get('name')==KAL and 235<v['t']<247:v['t']=late
    p['events'].sort(key=lambda v:v['t'])
    return p
def try60(seed):
    p=lane60()
    a=sim16(p,seed,208,Road60)
    if not alive51(a):return [stat51(a,(seed,-1))]
    rows=[]
    for i in (0,1,2):
        b=fork34(a,lane60(mode=i),340)
        z=stat51(b,(seed,i))
        z.update(dp0=a.dp,mid=a.kills,triggers=[l['targets']for l in b.log if l['event']=='trigger_cat' and l['t']>204],
            left=[l for l in b.stage.events if l['op']in ('steal','extract')and l['t']>205])
        rows.append(z)
    return rows
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(6) as pool:
        for a in pool.map(try60,range(48)):
            rows+=a
            save('v8_lane60',rows)
    for j in [-1,0,1,2]:
        sub=[a for a in rows if a['v'][1]==j]
        print(j,len(sub),[sum(r['t']>=t for r in sub)for t in (160,185,190,209,220,232,247,264,280,300,312,330)])
        if sub:print(max(sub,key=rank57))
