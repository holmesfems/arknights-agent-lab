"""JP13-15. Coin timing sensitivity and the extra Texas rotation. Isolated run."""
from flight14 import *

class Coins(Flight):
    # r7/WANG_ADOPTION.md: timing from an independent recording. In 14h,
    # (7,3) survives until 144.58. Test the nominal radius separately.
    radius_coin=3.5
    def __init__(self,p):
        super().__init__(p)
        self.cfg=dict(self.cfg,coin_radius=self.radius_coin,coin_interval=51/30,coin_windup=18/30)
    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies[i]
        if e['coins']:
            e['next']=self.t
            e['attack_clip']=(18/30,1.63)
    def hostile(self,e):
        n=e['coins']
        if not n:return super().hostile(e)
        k=len(self.log)
        pause=self.cfg['cancel_pause']
        self.cfg['cancel_pause']=19/30
        try:super().hostile(e)
        finally:self.cfg['cancel_pause']=pause
        if e['coins']<n:e['stop']=max(e['stop'],self.t+45/30)
        elif any(l['event']=='cancel' and l['id']==e['id'] for l in self.log[k:]):
            e['next']+=(e['interval']-self.cfg['coin_interval'])*100/e['last_speed']

class Nominal(Coins):
    radius_coin=3.75

def rotation(*,late=False,tx=149.83,stun=153.65,out=159.04,
             ash=159.24,cast=159.36,bind=160.65,knife4=None,kt3=170.65,cat4=172.24,
             catpos=(7,0),bagcast=127.75,**kw):
    p=op14(**{**dict(it3=77.4,it4=109.6,kt2=104.79,retire=121.23,flag=134.88,bagout=134.86,
                      mout=139.45,ethan=139.46,cut=not late),**kw})
    a=p['events']
    if late:a.extend([dev(109.12,'Knife',9,3),dev(110.44,'Camp',6,0)])
    for v in a:
        if v.get('name')==BAG and v['op']=='skill':v['t']=bagcast
    a.append(ret(144.58,M))
    if tx is not None:a.extend([dep(tx,T,3,0),skill(stun,T,2),ret(out,T)])
    a.extend([dep(ash,ASH,3,0),skill(cast,ASH),skill(bind,E,2)])
    if knife4 is not None:a.append(dev(knife4,'Knife',0,0))
    if kt3 is not None:a.append(skill(kt3,KAL,2))
    if cat4 is not None:a.append(dev(cat4,'Cat',*catpos))
    a.sort(key=lambda v:v['t'])
    return p

def run14(**kw):
    return rotation(**dict(dict(late=True,it3=75.97,it4=108.19,kt2=106.04,retire=120.07,knife4=167.34,cat4=175.32),**kw))

def sim15(p,seed=0,end=193,model=Coins):
    return sim12(p,seed=seed,end=end,model=model)

def inspect15(b):
    print(round(b.t,2),b.kills,b.dp,b.errors[:1],b.deaths,b.leaks)
    print([(r['action']['t'],r['before']['dp'])for r in b.actions if r['action']['t']>96])
    print([(l['t'],l['id'],l.get('target')) for l in b.log if l['event']=='aim' and l['t']>130][:9])

if __name__=='__main__':
    for f in [run14,rotation]:
        for m in (Nominal,Coins):
            print(f.__name__,m.__name__)
            inspect15(sim15(f(),model=m))
