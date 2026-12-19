"""Scan clock and roster sensitivity for Run 50; no changes to defaults."""
import math
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from run50 import historical, Run50, squad, r6, DEST

MODES=('deployment','floor','global0','global1','global2','every')
class Trial(Run50):
    boundary=None

    def assign(self,free,candidates):
        if self.boundary is None:
            return super().assign(free,candidates)
        before={e['id'] for e in candidates if e['block'] is None}
        super().assign(free,candidates)
        # Sensitivity only. Immediate radial approximation even in multi-blocks.
        for e in candidates:
            n=e['block']
            if n not in free or e['id'] not in before:
                continue
            p=self.units[n]['pos']
            d=math.dist(p,e['pos'])
            if .00001<d<.5:
                e['pos']=tuple(a+(z-a)*self.boundary/d for a,z in zip(p,e['pos']))

    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies[i]
        if e['name']=='浪裏玄跳':
            e['need']=self.fish_cost

    def scan_due(self,u):
        if self.mode=='deployment':
            return super().scan_due(u)
        # Initial scan on deployment even for alternative global clocks.
        now=math.floor(self.t*30+3e-6)
        if self.mode=='every':
            slot=now
        elif self.mode=='floor':
            slot=(now-math.floor(u['deployed']*30+3e-6))//3
        else:
            slot=(now-int(self.mode[-1]))//3
        if u.get('_trial_slot')==slot:
            return False
        u['_trial_slot']=slot
        return True

def trial(task):
    mode,delta,cost,*extra=task
    plan=squad.inputs()
    event=next(a for a in plan['events'] if a.get('name')==squad.HOS and a['op']=='deploy')
    event['t']=round(event['t']+delta/30,7)
    b=historical(Trial(dict(plan,seed=16)))
    b.mode,b.fish_cost=mode,cost
    if extra:
        b.boundary=extra[0]
    b.run(330,pause=136)
    def fish(i):
        return dict(events=[(x['event'],round(x['t'],4),x.get('name',x.get('source')),x.get('pos'))
                            for x in b.log if x.get('id')==i and x['event'] in ('block','unblock','burst','kill','leak')],
                    stage=[x for x in b.stage.events if x.get('id')==i],
                    damage={n:round(v) for n,v in b.credit.get(i,{}).items()})
    return dict(boundary=b.boundary,mode=mode,delta=delta,cost=cost,t=b.t,errors=b.errors,leaks=b.leaks,
                upper=fish(19),lower=fish(18),kills=[(round(x['t'],4),x['id']) for x in b.log
                if x['event']=='kill' and x['id']<len(squad.DATA['spawns'])][13:23])

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(trial,product(MODES,range(-3,4),(2,1))))
        rows.extend(pool.map(trial,product(('deployment','floor','every'),(-1,0),(2,),(.499999,.5,.500001))))
    r6.save(DEST/'block.json',rows,True)

