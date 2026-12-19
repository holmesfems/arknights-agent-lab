"""JP 920. Run from this folder in a dedicated process."""
import sys,json
from pathlib import Path
sys.path[:0]=['g28','g28/r50']
import replay,battle,lab_routes
from motion.modes import configure
replay.install()
import squad as s
from squad import *
battle.PRICES['Highland']=20
RULES['element_taken']=.70
for m in lab_routes.MODS.values():
    m['hp_pct']=m.get('hp_pct',0)+60

class Risk:
    def nerve(self,e,value,u):
        super().nerve(e,value*.70,u)
    def advance(self,dt):
        for n,u in list(self.units.items()):
            if u['base'].get('job')=='先鋒' and not u['token']:
                tick=min(10,int(self.t-u['deployed']+1e-7))
                u['hp']-=100*(tick-u.get('drain',0))
                u['drain']=tick
                if u['hp']<=0:self.remove(n,'death')
        super().advance(dt)
class Sim(Risk, Run50):pass
class Small(Risk,s.Battle):pass
configure(Small,'direct-contact3')
configure(Sim,'direct-contact3')
def base():
    p=inputs()
    p['events'][11]['cost']=20
    return p
def run(p,seed=0,hz=30,end=400):
    b=Sim(dict(p,seed=seed))
    r=b.run(end,[],hz)
    return b
def show(b):
    print(b.t,b.kills,b.life,b.errors[:1],b.leaks[:1],b.dp)
    for i,x in enumerate(b.actions):
        a=x['action']
        print(i,a['t'],a['op'],a.get('name',a.get('value')),x['before']['dp'],x['after']['dp'])
    for l in b.log:
        if l['event'] in ('death','kill','remove','leak'):print(l)
if __name__=='__main__':
    p=base()
    if len(sys.argv)>1:
        p['events']=[a for i,a in enumerate(p['events']) if i not in map(int,sys.argv[1:])]
    show(run(p))

