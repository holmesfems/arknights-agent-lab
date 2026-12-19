"""Counterfactual (human ruling 2026-12-13): of the two 操戈 from the initial 兵 walking in line,
the front one briefly leaves Tragodia's range so her normal attack lands on the rear one; the
front one then bursts from the splash/DoT before her next shot.  We make the front 操戈 (first
操戈 spawned at (9,2)) untargetable by Tragodia during [T0,T1]; splash and DoT still reach it.
Usage (from g275/r50): r50_front_out.py T0 T1 SEEDS [trace]"""
import sys, os, json
sys.path.insert(0, os.getcwd())
from model import battle
from study import assess
from g275.detectors import detectors
from engine import TRAG
battle.Stage=detectors(battle.Stage)
if os.environ.get('NO_LOWER_GLYPHS'):
    # What-if: in Run 50 the cells (9,3)-(9,5) under the initial 兵 are not glyph cells
    # (the recording shows no empty-glyph frame there).
    _S=battle.Stage
    class _NoLower(_S):
        def __init__(self,*a,**k):
            super().__init__(*a,**k)
            for q in ((9,3),(9,4),(9,5)): self.glyphs.pop(q,None)
    battle.Stage=_NoLower
T0,T1=float(sys.argv[1]),float(sys.argv[2]); seeds=[int(s) for s in sys.argv[3].split(',')]; trace=len(sys.argv)>4
orig=battle.Battle.in_range
def affected(self,e,u):
    ok=orig(self,e,u)
    if ok and u.get('name')==TRAG and e['name']=='操戈' and T0<=self.t<=T1:
        pair=[x for x in self.enemies.values() if x['name']=='操戈' and x is not e and orig(self,x,u)]
        # e is the front one of a pair in range (lower id = spawned first = ahead): treat as out of range
        if pair and e['id']<min(x['id'] for x in pair): return False
    return ok
battle.Battle.in_range=affected
if trace:
    on=battle.Battle.nerve
    def nerve(self,e,v,u):
        b=e.get('nerve',0); on(self,e,v,u)
        if e['name'] in('操戈','挟潮・来') and 30<self.t<52: print(f"t={self.t:5.2f} {e['name']}#{e['id']} +{v:6.1f} {b:6.1f}->{e.get('nerve',0):6.1f}")
    battle.Battle.nerve=nerve
rows=[]
for sd in seeds:
    r=assess("C",sd)
    rows.append(dict(seed=sd,prefix=r['prefix'],kills=r['kills'],end=round(r['end'],2),leak=[str(x)[:60] for x in r['leak']]))
print(json.dumps(dict(window=[T0,T1],rows=rows),ensure_ascii=False))
