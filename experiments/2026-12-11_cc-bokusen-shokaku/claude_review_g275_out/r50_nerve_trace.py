"""Trace nerve damage on the two 操戈 from the initial 兵 (C+, seed 27597): source of every increment."""
import sys, os, traceback
sys.path.insert(0, os.getcwd())
from model import battle
from study import assess
from g275.detectors import detectors
print('battle module:', battle.__file__)
battle.Stage=detectors(battle.Stage)
orig=battle.Battle.nerve
def nerve(self,e,value,u):
    before=e.get('nerve',0); b=e.get('burst',0)
    orig(self,e,value,u)
    if e['name']=='操戈' and self.t<40:
        caller=traceback.extract_stack(limit=3)[0]
        print(f"t={self.t:6.2f} id={e['id']} +{value:7.1f} nerve {before:7.1f}->{e.get('nerve',0):7.1f} burst={b} mark={e.get('mark')} dot={e.get('dot')} from line {caller.lineno}")
battle.Battle.nerve=nerve
assess("C",27597)
