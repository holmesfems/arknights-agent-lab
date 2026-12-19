"""FT S2M3 at P6, Y1. JP46: displayed 6 at first, then Mantra 10,
Flametail 16 after SilverAsh. Keep the discounted price for selection
and exchange the undiscounted price. No changes to the 12 other slots.
"""
from lane60 import *

FT='フレイムテイル'
COST[FT]=10
EXTRA[FT]=custom(FT,'先鋒',2313,671,392,0,2,1.05,'◎■',30,40,0,
    dict(grid='・・■・・\n・■■■・\n■■◎■■\n・■■■・\n・・■・・',
         atk=671*2.4,hits=2,dp_cast=13,stun=.5,targets=6,air=True))
EXTRA[FT].update(slot=2,cd=66)
_before61=s.inputs
s.inputs=lambda:dict(loadout={**_before61()['loadout'],FT:2})

class Flame61(Road60):
    use_y=True
    # S2 polls every 0.2 s. Membership belongs to this deployment.
    def __init__(self,p):
        super().__init__(p)
        if FT in self.load and not self.use_y:
            for prof,m in zip(self.spec[FT],(1,2.4)):
                prof.update(hp=2138,atk=636*m)
    def price(self,n):
        c=super().price(n)
        return c-4 if n==FT and self.use_y and not self.used[n] else c
    def cast(self,u):
        n=u['name']
        swap=n==ASH and not self.swapped and FT in self.load and self.use_y
        super().cast(u)
        if swap and self.prices.get(FT)==20:
            assert self.prices[MANTRA]==6
            self.prices[MANTRA]=10
            self.stock_sp.add(FT)
            self.record('swap61',low=self.price(MANTRA),high=self.price(FT))
        if n==FT:
            # The common engine handles both physical hits and stun.
            self.income=[pair for pair in self.income if pair[1]!=FT]
            self.dp=min(99,self.dp+13)
            self.record('income',name=FT,amount=13)
            u['field61']=dict(zone=tuple(u['area']),next=self.t+.2,end=self.t+10,orders=set())
    def field61(self):
        field=self.units.get(FT,{}).get('field61')
        if not field or self.t+1e-7>=field['end']:
            return set()
        orders=field['orders']
        if self.t+1e-7>=field['next']:
            while self.t+1e-7>=field['next']:
                field['next']+=.2
            new=[a for a in self.units.values() if a['pos'] in field['zone']
                 and not a['token'] and a['order'] not in orders]
            orders.update(a['order'] for a in new)
            if new:self.record('dodge_window',allies=[a['name'] for a in new])
        return orders
    def advance(self,dt):
        if FT in self.units:self.field61()
        super().advance(dt)
    def wound(self,i,u,atk,kind):
        if (kind=='physical' and not u.get('shield')
              and self.units.get(u['name']) is u and self.t>=u.get('_protected_until',0)):
            trait=u['name']==FT
            buff=FT in self.units and u['order'] in self.field61()
            if (trait and self.rng.random()<.25) or (buff and self.rng.random()<.50):
                self.record('miss61',id=i,target=u['name'])
                if trait:u['counter61']=True
                return
        super().wound(i,u,atk,kind)
    def attack(self,u):
        if u['name']!=FT or not u.get('counter61') or u['active']:
            return super().attack(u)
        p=u['p']
        old=self.stats[FT]['attacks']
        blocks=sum(e['block']==FT for e in self.enemies.values())
        u['p']=dict(p,hits=2,targets=max(1,blocks))
        try:super().attack(u)
        finally:u['p']=p
        if self.stats[FT]['attacks']>old:u['counter61']=False

class Plain61(Flame61):
    use_y=False
class NoBuff61(Flame61):
    def field61(self):return set()

def f61(*,wave=184.42,withdraw=185.38,tile=(6,0),turn_ft='right',knife=170.5,
        mode=3,cast=.11,txoff=156.66,**kw):
    p=lane60(mode=mode,**kw)
    p['loadout'].pop(EY)
    p['loadout'][FT]=2
    for v in p['events']:
        t,n=v['t'],v.get('name')
        if n==T and v['op']=='retreat' and t>150:v['t']=txoff
        if n==ASH and v['op']=='retreat' and t>180 and wave and 175<wave<188:
            v['t']=wave-.02
        if v.get('value')=='Knife' and 155<t<180:v['t']=knife
    if wave:
        p['events'] += [dep(wave,FT,*tile,turn_ft),skill(wave+cast,FT,2),ret(withdraw,FT)]
    p['events'].sort(key=lambda v:v['t'])
    return p

def dp61(b,t0=140):
    print(type(b).__name__,hist34(b))
    for a in b.actions:
        v=a['action'];n=v.get('name')
        if v['t']<t0:continue
        print(round(v['t'],3),n or v.get('value'),v['op'],a['before']['dp'],a['after']['dp'],a['after']['sp'].get(n,''))
    print([l for l in b.log if l['event'] in ('swap61','dodge_window','miss61') or
           l.get('name')==FT and l['event'] in ('attack','income','skill')])

if __name__=='__main__':
    for model in [Flame61,Plain61]:
        dp61(sim16(f61(),0,238,model))
