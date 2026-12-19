"""What-if (human ruling 2026-12-13): an enemy stays still for its whole attack motion, not only the
0.5 s windup. After each attack resolves (hit or paralysis cancel) we hold the enemy for POST more
seconds. Stacked on the front-操戈 ruling (r50_front_out.py, 35.6-37.2).
RETALIATE_PARA=1: talent-2 nerve also on paralysis-cancelled attacks.
Usage (from g275/r50): r50_pause.py POST WHO SEEDS   WHO = writer | all"""
import sys, os, json
POST=float(sys.argv[1]); WHO=sys.argv[2]; SEEDS=sys.argv[3]
sys.argv=['x','35.6','37.2',SEEDS]
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'r50_front_out.py'),encoding='utf8').read().split('rows=[]')[0]
exec(compile(src,'front','exec'))
from model import battle
from study import assess
oh=battle.Battle.hostile
def hostile(self,e):
    armed="swing" in e and e.get("stop",0)<=self.t+1e-8
    para=e.get("para",0)
    oh(self,e)
    if armed and para and "swing" not in e and os.environ.get("RETALIATE_PARA") and e["id"] in self.enemies:
        # human ruling 2026-12-13: a paralysis-cancelled attack still triggers Tragodia talent 2
        tr=self.units.get(TRAG)
        if tr and self.in_range(e,tr): self.nerve(e,tr["p"]["element_retaliate"],tr)
    if armed and "swing" not in e and (WHO=='all' or e['name']=='挟潮・来'):
        e["stop"]=self.t+POST
battle.Battle.hostile=hostile
rows=[]
for sd in [int(s) for s in SEEDS.split(',')]:
    r=assess("C",sd)
    rows.append(dict(seed=sd,prefix=r['prefix'],kills=r['kills'],end=round(r['end'],2),leak=[str(x)[:60] for x in r['leak']]))
print(json.dumps(dict(post=POST,who=WHO,rows=rows),ensure_ascii=False))
