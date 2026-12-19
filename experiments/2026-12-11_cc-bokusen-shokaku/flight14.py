"""Bird lock/impact sensitivity for the JP execution. No changes to frozen profiles."""
from aligned12 import *

class Flight(Aligned):
    # JP13 #5699/#5719/#5737. The release clip is known, the spawn and
    # travel estimates are not. d=10F/stamp brackets this bird's early aim.
    fly_frames=10
    travel_frames=13
    def __init__(self,p):
        super().__init__(p)
        self.cfg['fly_interval']=self.fly_frames/30
        self.bolts=[]
    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies.get(i)
        if e and e['name']=='雲中墨賊・蝕':
            e['next']=self.t
            e['_bird']=True
    def hostile(self,e):
        if not e.get('_bird'):return super().hostile(e)
        # New locks skip hidden units in the standard selector. A pending
        # windup is allowed to finish against the originally selected operator.
        u=self.units.get(INES)
        pending=e.get('swing',[])
        old=None
        if u and u['p'].get('stealth') and any(a is u for a in pending):
            old=u['p']
            u['p']=dict(old,stealth=False)
        try:super().hostile(e)
        finally:
            if old is not None:u['p']=old
        if not pending and e.get('swing'):
            self.record('bird_aim',id=e['id'],target=e['swing'][0]['name'])
    def hostile_hit(self,i,u,atk,kind):
        if self.enemies.get(i,{}).get('_bird') and kind=='physical':
            due=self.t+self.travel_frames/30
            self.bolts.append((due,i,u,atk))
            self.record('bird_fire',id=i,target=u['name'],due=due)
            return True
        return super().hostile_hit(i,u,atk,kind)
    def advance(self,dt):
        super().advance(dt)
        while self.bolts and self.bolts[0][0]<=self.t+1e-7:
            _,i,u,atk=self.bolts.pop(0)
            hit=super().hostile_hit(i,u,atk,'physical')
            self.record('bird_hit' if hit else 'bird_miss',id=i,target=u['name'])

def op14(**kw):
    return flag_stage(**{**dict(it3=75.97,cat2=77.29,it4=108.39,retire=120.36,
        cat3=124.1,m2=128.85,a2=129.47,bagout=134.8,flag=134.94),**kw})

if __name__=='__main__':
    for t in [108.39,109.7,110.13]:
        b=sim12(op14(it4=t),end=121,model=Flight)
        print(t,b.dp,b.deaths,b.errors,[(r['t'],r['event'],r['id'])for r in b.log if r['event'].startswith('bird_') and 105<r['t']<115])
