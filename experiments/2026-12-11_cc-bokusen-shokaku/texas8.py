"""CC 920, V8JP. JP squad using a borrowed P6 Tragodia, Texas S2 M3."""
from check8 import *

s.inputs=lambda:dict(loadout={**roster(),E:2,T:2})

class JP(Lure):
    def __init__(self,plan):
        super().__init__({k:v for k,v in plan.items() if k!='flag_module'})
        self.swap_pricing=False
        self.flag_module=plan.get('flag_module',True)
        # V8JP04/05/06 bracket the first suppression check between 19.60
        # and 20.01 s. Keep the later visible wall creation time unchanged.
        self._saved_center=None
        render=self.stage._print
        def print_glyphs(t,enemies,allies,effects):
            if self._saved_center and battle.CENTER not in self.units:
                allies=[*allies,self._saved_center]
            self._saved_center=None
            render(t,enemies,allies,effects)
        self.stage._print=print_glyphs
        if self.video:return
        for a in self.spec[ASH]:
            a.update(hp=2498,defense=542,potential=5)
        for a in self.spec[T]:
            a.update(hp=1828,defense=332,potential=6,cd=66)
        if self.flag_module:
            for a in self.spec[M]:a.update(hp=1715,defense=407)
    def center_spawn(self):
        super().center_spawn()
        # V8JP03: an intact Center prevents (4,3) from printing.
        self.units[battle.CENTER]['suppresses']=True
    def wound(self,i,u,atk,kind):
        super().wound(i,u,atk,kind)
        if i=='印字' and u['name']==battle.CENTER and battle.CENTER in self.units:
            self._saved_center=dict(u)
    def price(self,n):
        # Module Y reduces the first deployment by four, after S3 swaps.
        if n==T and not self.used[n] and not self.swapped and not self.swap_pricing:
            return super().price(n)-4
        return super().price(n)
    def cast(self,u):
        self.swap_pricing=True
        try:super().cast(u)
        finally:self.swap_pricing=False
    def advance(self,dt):
        if not self.video and self.flag_module and M in self.units:
            for u in self.units.values():
                if u['base'].get('job')=='先鋒':
                    u['hp']=min(u['max_hp'],u['hp']+5*dt)
        if not self.video and ASH in self.units:
            u=self.units[ASH]
            late=max(0,min(dt,self.t-u['deployed']-15))
            u['hp']=min(u['max_hp'],u['hp']+.005*u['max_hp']*(dt+late))
        super().advance(dt)

def test(p,seed=0,end=70,model=JP):
    return replay8(dict(p,events=sorted(p['events'],key=lambda a:a['t'])),end,seed,model)

def opener(order='post',ash=4.75,ines=.7,myrtle=1.63,tx=5.75,bag=5.25,tr=7,knife=10.5,high=17,leave=19.5,kal=26,cat=34.6,ms=36.25):
    p=hand()
    p['loadout'][T]=2
    e=p['events'][:4]
    e+= [dep(ines,INES,7,4),skill(ines+.15,INES,2),skill(myrtle,M,1),
         dep(ash,ASH,2,0),skill(max(ash+.15,ines+.3),ASH)]
    if order!='skip':e.extend([dep(tx,T,4,3),skill(tx+(.16 if order=='post' else 2.1),T,2),ret(tx+(.36 if order=='post' else 2.32),T)])
    if bag:e+=[dep(bag,BAG,4,3),ret(bag+.2,BAG)]
    e+= [dep(tr,TRAG,5,2,'up'),dev(knife,'Knife',0,4),dev(high,'Highland',4,3),ret(leave,M),
        dep(kal,KAL,4,1),ret(kal+.25,CLOSURE),dep(kal+.42,MANTRA,6,2),
        dev(cat,'Cat',9,3),skill(ms,MANTRA),skill(38.5,INES,2),skill(41.6,KAL)]
    p['events']=sorted(e,key=lambda x:x['t'])
    return p

def early(reset=19.60,leave=18.55,kal=26.85,cat=34.33,ms=36.25,flag=True,ks=39,ios=38.5):
    p=opener('pre',ash=3.31,ines=3.43,tx=.67,bag=4.2,tr=7.62,knife=9.30,
             high=15.64,leave=leave,kal=kal,cat=cat,ms=ms)
    p['flag_module']=flag
    for a in p['events']:
        if a['op']=='retreat' and a['name']==T:a['t']=3.42
        if a['op']=='skill' and a['name']==KAL:a['t']=ks
        if a['op']=='skill' and a['name']==INES and a['t']>30:a['t']=ios
    if reset is not None:p['events'].append(dev(reset,'ResetCenter',4,2))
    p['events'].sort(key=lambda a:a['t'])
    return p

def report8(b):
    print('stop',b.t,b.kills,b.dp,b.errors,b.leaks,b.deaths,b.prices)
    for a in b.actions:
        v=a['action']; n=v.get('name',v.get('value'))
        print(round(v['t'],2),n,v['op'],a['before']['dp'],a['after']['dp'],a['after']['sp'].get(n,''))
    print('hp',[(n,int(u['hp']))for n,u in b.units.items()])
if __name__=='__main__':
    report8(test(early()))
