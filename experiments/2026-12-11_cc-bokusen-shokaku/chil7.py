"""Offline 920 variant 39790707508. Run from this directory only."""
from resume920 import *
CH='チルチャック'
COST.update({CH:8,WANG:11,ASH:12,T:7,BAG:11,INES:9,CLOSURE:15})
EXTRA[CH]=custom(CH,'先鋒',2280,560,342,0,1,1/1.12,'◎■■',10,10,3,dict(type='none'),taunt=-1)
EXTRA[CH].update(slot=1,auto=True,recovery='attack',cd=31)
EXTRA[SAI].update(slot=3,initial=7,need=20,duration=10,skill=dict(type='none',dp_cast=10,block=0))
party={CLOSURE:2,ASH:3,INES:3,T:2,KAL:3,SAI:3,CH:1,TRAG:3,WANG:2,MANTRA:3,BAG:2,ASC:2,E:2}
s.inputs=lambda:dict(loadout=party)
class Video(Resume):
    def __init__(self,events,video=False,pot=6,rolls=(8,8,8,8),borrow=False,seed=0,m=3,flag="Y",speed=7):
        super().__init__(dict(contract='five',loadout=party,model={'trago_potential':2 if borrow else 6},events=events,seed=seed))
        self.flag=flag;  self.rolls=iter(rolls)
        self.prices.update({KAL:17 if video else 18,CLOSURE:14 if video else 15,CH:10-(pot>=2)-(pot>=6),TRAG:30 if borrow else 28})
        self.spec[CLOSURE][0]['floor']=-6 if video else -5
        for a in self.spec[CH]:a.update(cd=31 if pot>=3 else 35,interval=100/(100+speed+5*(pot>=4)),need=[12,12,11,10][m])
        for a in self.spec[T]:a.update(cd=60,hp=2050)
        for a in self.spec[KAL]:a.update(hp=2756 if video else 2650)
        for i,a in enumerate(self.spec[TRAG]):
            a.update(atk=(572 if borrow else 595)*(2.25 if i else 1),burst_aspd=-20 if borrow else -24,potential=2 if borrow else 6)
        for a in self.spec[WANG]:a.update(atk=756 if video else 729,stone_bonus=.15 if video else .13,stone_ignore=13 if video else 12)
    def price(self,n):
        if n==INES and not self.used[n] and self.beacon is None:return 0
        if n==T and self.used[n]:return 20*(2+min(2,self.used[n]))//2
        return max(0,super().price(n)-self.rebate)
    def cast(self,u):
        if u['name']==ASH and not self.swapped:
            self.prices.update({T:16,MANTRA:11})
            self.stock_sp.update([T,CH,SAI,KAL,MANTRA])
            self.swapped=True
        super().cast(u)
    def dispatch(self,a):
        ground=a['op']=='deploy' and self.rebate and self.spec[a['name']][0]['tile']=='MELEE'
        super().dispatch(a)
        if ground and self.flag=="Y":self.dp+=2
    def attack(self,u):
        n=u["name"]
        count=self.stats[n]["attacks"]
        super().attack(u)
        if n==CH and self.stats[n]["attacks"]>count:
            # remove inherited +15% flag speed and use Y +12 additive
            bonus=(12 if self.flag=="Y" else 15) if SAI in self.units and battle.near(self.units[SAI]["pos"],u["pos"]) else 0
            u["next"]=round((round(self.t*30)+round(30/(1/u["p"]["interval"]+bonus/100)))/30,7)-1e-7
    def advance(self,dt):
        c=self.units.get(CH)
        if c and c['active'] and self.t+1e-8>=c['end']:
            gain=next(self.rolls,7)
            self.dp+=gain
            self.record('pick',amount=gain,dp=self.dp)
        super().advance(dt)
def plan(t=2.6,ch=3.65,knife=6.3,tr=18.7,h=19.35,w=24.6):
    return [dep(0,CLOSURE,2,1),dev(0,'Center',4,2),skill(.1,CLOSURE,2),
        dep(.25,ASH,3,1,'down'),dep(.3,INES,9,3,'down'),skill(.5,ASH),
        dep(t,T,4,3),skill(t+.2,T,2),dep(t+.4,KAL,4,1,'down'),ret(t+.45,T),
        dep(ch-.5,SAI,3,2,'down'),dep(ch,CH,4,3),skill(ch+1.1,SAI),
        dev(knife,'Knife',0,4),ret(tr-.1,SAI),dep(tr,TRAG,5,2),dev(h,"Highland",3,2),
        ret(h+.1,CH),skill(19.6,KAL),dep(w,WANG,2,2),stone(24.75,9,4),stone(29.6,9,3),
        ret(29.65,KAL),dep(29.7,MANTRA,6,2),ret(30.3,CLOSURE),dep(33,INES,7,4,'left'),
        skill(34.4,TRAG),stone(36.5,9,3),skill(38.3,MANTRA),ret(39,INES),dep(39.2,BAG,9,3,'up'),stone(42.3,8,2),stone(47.3,7,1),stone(52,4,3),ret(53,BAG),ret(57,ASH),dep(63.4,CH,7,0,'left'),dep(73,ASC,7,4,'left'),skill(78.2,ASC,2)]
def sim(events=None,end=170,**kw):
    b=Video(plan() if events is None else events,**kw)
    b.run(end,[],30)
    return b
def trace(b):
    print('end',b.t,b.kills,b.dp,b.errors,b.leaks,b.deaths)
    for a in b.actions:
        x=a['action'];print(x['t'],x.get('name',x.get('value')),a['before']['dp'],a['after']['dp'])
    print([l for l in b.log if l['event'] in ('pick','income','skill','kill')][-24:])
    print([(n,u['sp'],int(u['hp'])) for n,u in b.units.items()])
if __name__=='__main__':trace(sim(video=True))






