"""JP 920 Bagpipe M3. S2 and S3 share the same module and potential.
SP regeneration lock while delivering S2 is an estimate (see lock22).
No JP observations are input to the model.
"""
from coin21 import *
class BagMixin:
    lock22=.5
    bag_proc=True
    def __init__(self,p):
        # The legacy operator table contains only S3. Read the operator's
        # unskilled profile and replace the skill before any action.
        slot=p['loadout'][BAG]
        if slot==2:
            p=dict(p,loadout={**p['loadout'],BAG:3})
        super().__init__(p)
        if slot==2:
            self.load[BAG]=2
            profile=dict(self.spec[BAG][0],initial=0,need=12,duration=0,auto=False)
            self.spec[BAG]=(profile,dict(profile,hits=2,atk=profile['atk']*2))
    def create(self,n,pos,facing,base,price=0,token=False):
        u=super().create(n,pos,facing,base,price,token)
        if n==BAG and self.load[n]==2:
            u['sp']=min(12,u['sp']+base.get('self_sp',0))
            u['s2lock']=self.t
            self.record('bag_start',sp=u['sp'])
        return u
    def advance(self,dt):
        u=self.units.get(BAG)
        if u and self.load[BAG]==2 and self.t-dt<u['s2lock']:
            saved=u['sp']
            super().advance(dt)
            u['sp']=min(u['sp'],saved+max(0,self.t-u['s2lock']))
            return
        super().advance(dt)
    def impact_attack(self,u,p,saved):
        return super().impact_attack(u,p,saved)*p.get('_bpipe_scale',1)
    def attack(self,u):
        if u['name']!=BAG or u['next']>self.t+1e-8 or u['stun']>self.t:
            return super().attack(u)
        s2=self.load[BAG]==2 and u['sp']+1e-6>=4
        p=u['p']
        # Waiting without a target must not advance the crit sequence.
        pending=self.rng.getstate()
        proc=self.bag_proc and self.rng.random()<.28
        if s2 or proc:
            u['p']=dict(p,targets=1+int(proc),hits=2 if s2 else p['hits'],
                    _bpipe_scale=(2 if s2 else 1)*(1.3 if proc else 1))
        old=self.stats[BAG]['attacks']
        try:super().attack(u)
        finally:u['p']=p
        if self.stats[BAG]['attacks']>old:
            if s2:
                u['sp']=max(0,u['sp']-4)
                u['s2lock']=self.t+self.lock22
            self.record('bag_swing',s2=s2,talent=proc,sp=round(u['sp'],3))
        else:
            self.rng.setstate(pending)
    def wound(self,i,u,atk,kind):
        if u.get('shield') and self.units.get(u['name'])is u:
            self.record('shield_source',name=u['name'],source=i,kind=kind)
        super().wound(i,u,atk,kind)
class S2(BagMixin,Middle):pass
def equip(p,slot=2):
    p['loadout'][BAG]=slot
    if slot==2:p['events']=[v for v in p['events']if not(v.get('name')==BAG and v['op']=='skill')]
    return p
def probe22(v):
    fr,r,rg,g,sg=v
    class Model(S2):
        reach=rg
        gates=g,6
        soldier_start=('enemy_10164_tjgxb',fr/30)
        def __init__(self,p):
            super().__init__(p);self.stage.absorb_radius=r
            self.cfg['block_soldier']=sg
    b=sim16(equip(run21()),0,225,Model)
    hit=[l['t']for l in b.log if l['event']=='attack' and l['name']==INES and 77.5<l['t']<90]
    dp=[a['before']['dp']for a in b.actions if 97<a['action']['t']<100]
    return dict(v=v,dp=dp[0] if dp else b.dp,t=round(b.t,3),k=b.kills,ks=intervals(b),ines=len(hit),
      shield=[(l['t'],l['source'],l['name'])for l in b.log if l['event']=='shield_source'and l['t']>105],
      dead=b.deaths,err=b.errors[:1],leak=b.leaks[:1])
if __name__=='__main__':
    jobs=list(product([0,18,30,36,39,42,45,48],[.8,.9],[.1,.25],[0,6,12],[False,True]))
    with ProcessPoolExecutor(6)as ex:rows=list(ex.map(probe22,jobs))
    save('v8_probe22',rows)
    print(Counter(int(x['t'])for x in rows),Counter(x['ines']for x in rows))
    for r in sorted(rows,key=lambda q:(q['t'],q['k']),reverse=True)[:2]:print(r)
