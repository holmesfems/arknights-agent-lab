"""Trace C+ 操戈 #60/#61 (from initial 兵 (9,2)) and every ground enemy near them, seed 27597, 20-40 s."""
import sys, os
from math import dist
sys.path.insert(0, os.getcwd())
from model import battle
from study import assess
from g275.detectors import detectors
Base=detectors(battle.Stage)
class Stage(Base):
    def tick(self, t, enemies, allies):
        es=list(enemies)
        if 20<=t<=40 and abs(t*2-round(t*2))<1e-6:
            for s in es:
                if s['name']=='操戈' and s['id'] in (60,61):
                    near=[(e['id'],e['name'],[round(v,2) for v in e['pos']],e.get('stacks',0),bool(e.get('block'))) for e in es
                          if e is not s and not e.get('air') and not e.get('hidden') and dist(s['pos'],e['pos'])<=1.5]
                    print(t,s['id'],[round(v,2) for v in s['pos']],'block',s.get('block'),'near',near)
        return super().tick(t, enemies, allies)
battle.Stage=Stage
assess("C",27597)
