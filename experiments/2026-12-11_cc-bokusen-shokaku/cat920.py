from sweep920 import *
from math import dist
COST.update({T:9,Z:9})
class Ten(Sweep):
    def cast(self,u):
        if u['name']==ASH and not self.swapped:
            bench=[k for k in self.load if not self.used[k]]
            priority=[n for n in bench if self.spec[n][0]['job'] in ('術師','狙撃','前衛')]
            lo=min(bench,key=self.price)
            hi=max(priority or bench,key=self.price)
            self.prices[hi],self.prices[lo]=self.price(lo),self.price(hi)-(4 if lo==T else 0)
            self.swapped=True
            self.stock_sp.update(k for k in bench if self.price(k)<19)
        super().cast(u)
    def create(self,n,*a,**kw):
        u=super().create(n,*a,**kw)
        if n==KAL:u['air_block']=True
        return u
    def can_block(self,e,u):
        if u['name']==KAL:
            return dist(e['pos'],u['pos'])<=.73+e.get('block_width',.25)
        return super().can_block(e,u)
    def dispatch(self,a):
        if a.get('value')!='Cat':return super().dispatch(a)
        q=tuple(a['pos'])
        require(TRAG in self.units and self.units[TRAG]['active'] and self.t>=self.catready
            and q not in BANNED and q not in self.reserved() and TILES[q]['buildableType']=='MELEE','cat unavailable')
        self.dp=self.pay(5,a)
        self.cat=dict(q=q,until=self.t+10)
        self.catready=self.t+35
    def engagement(self):
        c=self.cat
        if c and TRAG in self.units:
            q=c['q']
            # Approximate the first arrival by contact. No rerouting of distant targets.
            if 'pulse' not in c and any(dist(e['pos'],q)<=.55 and e['name']!='抜山' for e in self.visible()):
                c.update(pulse=self.t,until=self.t+6)
                self.catready=self.t+25
                self.record('trigger_cat',pos=q)
            if self.t>=c['until']-1e-7:self.cat=None
            elif self.t+1e-7>=c.get('pulse',1e4):
                c['pulse']+=.5
                u=self.units[TRAG]
                for e in self.visible():
                    if dist(e['pos'],q)<=1.65:
                        e['bind']=max(e['bind'],c['until'])
                        self.hit(TRAG,e,u['atk']*1.5,'arts')
                        self.nerve(e,u['atk']*.25,u)
        super().engagement()
def current():
    p=start()
    p['events']=[
        dep(0,CLOSURE,2,2),dev(0,'Center',3,1),skill(.2,CLOSURE,2),dep(.45,M,3,0,'down'),
        skill(1.6,M,1),dep(2.83,ASH,2,0),dep(4.2,INES,7,4),skill(4.33,INES,2),skill(4.45,ASH),
        dep(9.4,BAG,3,2),ret(9.52,BAG),dep(9.66,TRAG,5,2,'left'),dev(9.8,'Knife',0,4),
        dev(18,'Highland',4,3),dev(19.33,'ResetCenter',3,1),ret(23.2,M),dep(26,KAL,4,1),
        ret(30,CLOSURE),dep(30.2,MANTRA,6,2),skill(36.6,INES,2),dev(37.9,'Cat',9,4),skill(39.4,MANTRA)]
    return p
def trial(p=None,seed=0,end=400,hz=30,frames=()):
    p=p or current()
    b=Ten(dict(p,seed=seed,events=sorted(p['events'],key=lambda a:a['t'])))
    b.run(end,frames,hz)
    return b
def check(b):
    print(b.t,b.kills,b.dp,b.errors,b.leaks,b.deaths[:6])
    print([(i,int(e['hp']),e['block'])for i,e in b.enemies.items()][:12])
    print([(l['t'],l.get('name',l.get('id')))for l in b.log if l['event'] in ('block','trigger_cat','skill')][-14:])
if __name__=='__main__':check(trial())
