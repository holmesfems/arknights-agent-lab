"""What-if (audit only, simulator untouched): 操戈 vanishes right after spawning.
Human observation 2026-12-13: a 操戈 disappears immediately by its own effect, buffing 挟潮・来.
Modes:  vanish  = every 操戈 is removed on the tick after it appears; it buffs the nearest
                  挟潮・来 anywhere on the field if one exists (same bonus as the model), else none.
        any     = 操戈 buffs the nearest eligible ground enemy at any distance (C+ rule without 0.8).
        r1.0 / r1.2 ... = C+ rule with the absorb radius widened from 0.8 to the given value.
Run from g275/r50:  python -B -X utf8 ../../claude_review_g275_out/r50_soldier.py MODE SEEDS"""
import sys, os, json
from math import dist
sys.path.insert(0, os.getcwd())
from model import inputs, battle
from study import assess
from g275.detectors import detectors
from battle_stage import KEY, DATA
mode=sys.argv[1]; seeds=[int(s) for s in sys.argv[2].split(',')]
SOLDIER,COURIER,WRITER='操戈','餉事','挟潮・来'
Base=detectors(battle.Stage)
class Stage(Base):
    def tick(self, t, enemies, allies):
        eff=super().tick(t, enemies, allies)
        es=list(enemies.values()) if isinstance(enemies,dict) else list(enemies)
        gone={a['id'] for a in eff if a.get('op')=='absorb'}
        for s in es:
            if s['name']!=SOLDIER or s.get('hidden') or s['id'] in gone: continue
            pool=[e for e in es if e['name'] not in (SOLDIER,COURIER) and not e.get('air') and not e.get('hidden')
                  and e.get('stacks',0)<3 and (e['name']==WRITER or mode!='vanish')]
            if mode.startswith('r'): pool=[e for e in pool if dist(s['pos'],e['pos'])<=float(mode[1:])]
            tgt=min(pool,key=lambda e:dist(s['pos'],e['pos']),default=None)
            if tgt is None and mode!='vanish': continue
            if tgt is not None:
                power=DATA["enemies"][KEY[SOLDIER]]["base"]["atk"] if self.cfg.get("base_transfer") else s["atk"]
                bonus=tgt.setdefault("_bonus",dict(atk=.3*power,defense=s["defense"],res=s["res"]))
                for k,v in bonus.items(): tgt[k]+=v
                tgt["stacks"]=tgt.get("stacks",0)+1
            eff.append(dict(op='absorb',id=s['id'],target=tgt['id'] if tgt else None)); gone.add(s['id'])
        return eff
battle.Stage=Stage
rows=[]
for sd in seeds:
    r=assess("C",sd)
    rows.append(dict(seed=sd,prefix=r['prefix'],kills=r['kills'],end=round(r['end'],2),exec=r['executed'],leak=[str(x)[:70] for x in r['leak']]))
print(json.dumps(dict(mode=mode,rows=rows),ensure_ascii=False))
