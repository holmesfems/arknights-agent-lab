"""Run from the experiment directory, isolated from earlier replay scripts."""
from asc920 import opening
from wall920 import *
from collections import Counter
import itertools,random
E='イーサン'
COST[E]=17
EXTRA[E]=custom(E,'特殊',2430,802,337,30,0,3.5,'■■■・\n■◎■■\n■■■・',0,25,30,
                dict(atk=802*1.7),targets=99,taunt=-1)
EXTRA[E].update(slot=2,cd=60)
s.inputs=lambda:dict(loadout={**roster(),E:2})
actors=json.loads(Path('motion920.json').read_text('utf8'))['actors']
def timing(actor,anim):
    values=[]
    for sk in actors[actor]['spine']:
        a=next(a for a in sk['animations'] if a['name']==anim)
        values.append((round(next(t for n,t in a['events'] if n=='OnAttack')*30),round(a['duration']*30)))
    assert len(values)==2 and values[0]==values[1]
    return values[0]
clips={E:[timing('char_355_ethan','Attack')]*2,
       ASC:[timing('char_4132_ascln',k) for k in ('Attack_A','Skill_2')],
       TRAG:[timing('char_1042_phatm2',k) for k in ('Attack_1','Skill_2_Loop_1')],
       MANTRA:[timing('char_4204_mantra','Attack')]*2}
assert clips[E][0][0]==actors['char_355_ethan']['clips']['Attack']['event']
class Resume(Ten):
    def __init__(self,plan):
        super().__init__(plan)
        for a in self.spec[TRAG]:a.update(atk=595,potential=6,burst_aspd=-24)
        for n in (E,ASC):
            if n in self.spec:
                for a,(event,length) in zip(self.spec[n],clips[n]):
                    a['delay']=event/30*min(1,a['interval']*30/length)
    def special(self,a):
        if a['value']!='Anchor':return super().special(a)
        require(KAL in self.units and tuple(a['pos']) not in self.units[KAL]['area'],'anchor in range')
        super().special(a)
        for e in self.enemies.values():
            if e['block']==KAL or e['block'] in self.relocate:
                e['block']=None
    def attack(self,u):
        n=u['name']
        if n not in clips:return super().attack(u)
        before=len(self.windups)
        old=self.cfg['ally_windup']
        f,d=clips[n][int(u['active'])]
        delay=f/30*min(1,u['p']['interval']*30/d)
        self.cfg['ally_windup']=delay
        try:super().attack(u)
        finally:self.cfg['ally_windup']=old
        if n in clips:
            for i in range(before,len(self.windups)):
                a,shot,*v=self.windups[i]
                release=round(self.t+delay,7)
                self.windups[i]=(release,(release,*shot[1:]),*v)
                if self.log[-1]['event']=='attack':self.log[-1].update(launch=release,impact=None if any(v) else release)
    def engagement(self):
        # S2: slow, not bind. Approximate contact for luring; see notes.
        c=self.cat
        self.cat=None
        if c and TRAG in self.units and self.t<c['until']-1e-7:
            self.cat=c
            q=c['q']
            if 'pulse' not in c and any(dist(e['pos'],q)<=.55 and e['name']!='抜山' for e in self.visible()):
                c.update(pulse=self.t,until=self.t+6)
                self.catready=self.t+25*RULES['redeploy_factor']
                self.record('trigger_cat',pos=q)
            if self.t+1e-7>=c.get('pulse',1e4):
                c['pulse']+=.5
                u=self.units[TRAG]
                for e in self.visible():
                    if dist(e['pos'],q)<=1.65:
                        e.update(slow=.2,slow_end=max(e['slow_end'],c['until']))
                        self.hit(TRAG,e,u['atk']*1.5,'arts')
                        self.nerve(e,u['atk']*.25,u)
        battle.Battle.engagement(self)
    def advance(self,dt):
        if E in self.units:
            for e in self.visible():
                if not e['air'] and self.affected(e,self.units[E]):
                    e.setdefault('percent_slows',{})['ethan']=(.8,self.t)
        super().advance(dt)
    def hit(self,n,e,atk,kind,ignore=0):
        super().hit(n,e,atk,kind,ignore)
        if n==E and E in self.units and e['id'] in self.enemies and not e['hidden']:
            if self.rng.random()<(.84 if self.units[E]['active'] else .28):
                e['bind']=max(e['bind'],self.t+3.5)
                self.record('ethan_bind',id=e['id'])
    def wound(self,i,u,atk,kind):
        if u['name']==E and not u.get('shield') and kind in ('physical','arts') and self.rng.random()<.5:
            self.record('miss',id=i,target=E)
            return
        super().wound(i,u,atk,kind)
def run13(p,seed=0,end=500,hz=30):
    b=Resume(dict(p,events=sorted(p['events'],key=lambda x:x['t']),seed=seed))
    b.run(end,[],hz)
    return b
def candidate(op=E,tile=(3,1,'right'),cat=(9,4),mt=29.9,it=33.4,kt=40.35,swap=40,delay=0,knife=True):
    p=opening()
    p['loadout'][E]=2
    e=p['events'][:16]
    if knife:e.append(dev(14,'Knife',0,0))
    e.extend([skill(mt,MANTRA),skill(it,INES,2),dev(33.9,'Cat',*cat),ret(swap,INES),
        dep(swap+.2,op,*tile),skill(kt,KAL),skill(swap+(.2+21.2 if op==E else 5.4)+delay,op,2)])
    p['events']=sorted(e,key=lambda x:x['t'])
    return p
if __name__=='__main__':
    for n in (E,ASC):
        b=run13(candidate(n));check(b)
        print([l for l in b.log if l.get('event') in ('kill','death')][-10:])
