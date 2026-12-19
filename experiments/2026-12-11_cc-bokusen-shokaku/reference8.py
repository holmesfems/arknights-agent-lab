"""Video 39810040170 baseline. Game time from cooldown readouts, not movie time."""
from sweep8 import *
def original():
    p=sweep8()
    for n in (T,Z,EY):del p['loadout'][n]
    p['events']=[dep(0,CLOSURE,2,2),dev(.03,'Center',4,2),skill(.1,CLOSURE,2),
        dep(.3,M,3,3,'up'),dep(.65,INES,7,4),skill(.85,INES,2),skill(1.4,M,1),
        dep(4.6,ASH,2,0),skill(4.8,ASH),dep(7.1,BAG,4,3),ret(7.3,BAG),
        dep(7.5,TRAG,5,2,'up'),dev(10.01,'Knife',0,4),dev(18.8,'Highland',4,3),
        ret(19,M),dep(28.5,KAL,4,1),ret(30.35,CLOSURE),dep(30.8,MANTRA,6,2),
        dev(34.33,'Cat',9,3),skill(36.2,MANTRA),skill(38.5,INES,2),
        dev(48.3,'Knife',9,3),ret(50,ASH),dep(56.7,ASC,6,1,'down'),skill(57.1,ASC,2)]
    return p
class Match(Resume):
    def __init__(self,p):
        super().__init__(p)
        self.video=Z not in self.load
        if self.video:
            self.dp=self.min_dp=10
            self.prices.update({CLOSURE:13,M:8,INES:9,ASH:11,BAG:12,KAL:17,MANTRA:19,ASC:19})
            for i in (0,1):
                if M in self.spec:
                    self.spec[M][i].update(hp=1715,defense=407)
                self.spec[CLOSURE][i].update(floor=-6,atk=595*(1.8 if i else 1),interval=1/1.08)
                self.spec[ASH][i].update(hp=2498,defense=542)
                self.spec[KAL][i].update(hp=2756,defense=397.8,atk=535*(2.5 if i else 1))
                self.spec[ASC][i].update(hp=2253,interval=3.5/1.16)
                self.spec[MANTRA][i].update(atk=873*(3.75 if i else 1),paralyze=1.7,retain=.18,cd=64)
        else:
            for a in self.spec[ASH]:a.update(hp=2318,defense=497)
    def advance(self,dt):
        if self.video:
            if M in self.units:
                for u in self.units.values():
                    if u['base'].get('job')=='先鋒':u['hp']=min(u['max_hp'],u['hp']+5*dt)
            if ASH in self.units:
                u=self.units[ASH]
                u['hp']=min(u['max_hp'],u['hp']+.005*u['max_hp']*dt*(1+(self.t-u['deployed']>15)))
        super().advance(dt)
class Print(Match):
    def center_spawn(self):
        super().center_spawn()
        self.units[battle.CENTER]['suppresses']=False
class Contact(Print):
    def can_block(self,e,u):
        if u['name']==KAL:return dist(e['pos'],u['pos'])<=1.03
        return super().can_block(e,u)
def replay8(p=None,end=160,seed=0,model=Match):
    b=model(dict(p or original(),seed=seed))
    b.run(end,[],30)
    return b
def trace(b):
    print(b.t,b.kills,b.errors,b.deaths,b.leaks)
    print([(a['action']['t'],a['before']['dp'],a['after']['dp'])for a in b.actions])
    print([(l['t'],l.get('amount'),l.get('name'))for l in b.log if l['event']=='income'])
    print([(n,int(v['hp']),round(v['sp'],2))for n,v in b.units.items()])
if __name__=='__main__':trace(replay8())








