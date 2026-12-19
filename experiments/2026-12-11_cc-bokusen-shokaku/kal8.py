"""39810040170 and V8JP07 onward. Kal'tsit the Esperanta, S2M3."""
from texas8 import *

# This experiment uses its own process like chil7.py and check8.py.
EXTRA[KAL].update(slot=2,initial=28,need=35,duration=-1,
    skill=dict(atk=1275,type='true',grid='・■■・・\n■■■■■\n■◎■■■\n■■■■■\n・■■・・'))
s.inputs=lambda:dict(loadout={**roster(),E:2,T:2,KAL:2})

class Medic(JP):
    radius=1.5       # provisional until measured
    projectile=.7    # combined windup and travel, seconds
    def __init__(self,p):
        super().__init__(p)
        self.medicine=[]
        if self.video:
            self.spec[KAL][1]['atk']=535*2.5

    def can_block(self,e,u):
        # V8JP06: (4,1) does not stop a walker following the top row.
        if u['name']==KAL:
            return dist(e['pos'],u['pos'])<=.73+e.get('block_width',.2)
        return super().can_block(e,u)
    def cast(self,u):
        super().cast(u)
        if u['name']==KAL:
            u.pop('anchor',None)
            u.update(ammo=10,end=float('inf'))
    def attack(self,u):
        if u['name']!=KAL or not u['active']:return super().attack(u)
        if self.t<u['stun'] or self.t+1e-8<u['next'] or not u['ammo']:return
        hits=self.targets(u)
        if hits:
            mark=min(hits,key=lambda e:e['remaining'])
            who=mark['id']
        else:
            allies=[v for v in self.units.values() if v['pos'] in u['area'] and v['hp']<v['max_hp'] and not v['token']]
            if not allies:return
            mark=min(allies,key=lambda v:v['hp']/v['max_hp'])
            who=mark['name']
        u['ammo']-=1
        u['next']=self.t+round(u['p']['interval']*30)/30
        self.stats[KAL]['attacks']+=1
        self.medicine.append((self.t+self.projectile,mark,u['atk']))
        self.record('medic_fire',target=who,ammo=u['ammo'],at=mark['pos'])
        if not u['ammo']:u['end']=self.t+self.projectile
    def advance(self,dt):
        super().advance(dt)
        while self.medicine and self.t+1e-7>=self.medicine[0][0]:
            _,mark,atk=self.medicine.pop(0)
            q=mark['pos']
            foes=[e for e in self.visible() if dist(e['pos'],q)<=self.radius]
            allies=[u for u in self.units.values() if not u['token'] and dist(u['pos'],q)<=self.radius]
            self.record('medic_impact',at=q,targets=[e['id'] for e in foes],
                        heals=[u['name'] for u in allies],attack=atk)
            for e in foes:
                self.hit(KAL,e,atk*3.8,'true')
                e.update(slow=.2,slow_end=max(e['slow_end'],self.t+5))
            for u in allies:
                u['hp']=min(u['max_hp'],u['hp']+2*atk)

def trial(video=False,kt=32.27,cat=33.83,ms=38.4,ios=39.0,kal=26.68,reset=19.60,**kw):
    if video:
        p=ref()
        e=p['events'][:21]
        e[18]['t'],e[19]['t'],e[20]['t']=cat,ms,ios
        # The reference's Center vanishes by the first print.
        if reset is not None:e.append(dev(reset,'ResetCenter',4,2))
        p['events']=e
    else:
        p=early(reset=reset,kal=kal,cat=cat,ms=ms,ios=ios,**kw)
        p['events']=[a for a in p['events'] if a.get('name')!=KAL or a['op']!='skill']
    p['loadout'][KAL]=2
    p['events'].append(skill(kt,KAL,2))
    p['events'].sort(key=lambda e:e['t'])
    return p

def med(p,seed=0,end=95,model=Medic):return test(p,seed,end,model)
def summary(b):
    print(round(b.t,2),b.kills,b.dp,b.errors,b.deaths,b.leaks)
    print([(round(l['t'],2),l.get('id'),l.get('source')) for l in b.log if l['event']=='kill'][:16])
    print([(round(l['t'],2),l.get('targets'))for l in b.log if l['event'] in ('medic_impact','trigger_cat')][:12])
if __name__=='__main__':
    for v in (True,False):summary(med(trial(v),end=54))
