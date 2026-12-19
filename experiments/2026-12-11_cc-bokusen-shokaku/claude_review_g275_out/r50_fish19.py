"""Events of fish #19 and stage events 85-116 s. mode: base (C) | front (C+ with the front-操戈 ruling)."""
import sys, os, runpy
mode=sys.argv[1]
if mode=='front':
    sys.argv=['x','35.6','37.2','27597']
    import builtins
    src=open(os.path.join(os.path.dirname(__file__),'r50_front_out.py'),encoding='utf8').read().split('rows=[]')[0]
    exec(compile(src,'front','exec'))
    from model import battle
else:
    sys.path.insert(0, os.getcwd())
    from model import battle
from study import assess
rec=battle.Battle.record
def record(self,ev,**kw):
    rec(self,ev,**kw)
    if 85<=self.t<=116.5 and (kw.get('id')==19 or kw.get('target')==19 or ev in('capture','leak') ):
        if ev=='hit' and kw.get('target')!=19: return
        print(f"{self.t:6.2f} {ev} {({k:v for k,v in kw.items() if k in('id','name','pos','source','target','amount')})}")
battle.Battle.record=record
import battle_stage
Base=battle_stage.Stage
olog=Base._log
def _log(self,t,op,**kw):
    olog(self,t,op,**kw)
    if 95<=t<=116.5 and (kw.get('id')==19 or op in('write','steal','erase')): print(f"{t:6.2f} STAGE {op} {kw}")
Base._log=_log
oe=battle.Battle.engagement
def engagement(self):
    if abs(self.t-106.0)<1e-6:
        h=self.units.get('斬業ホシグマ')
        print('106.0 glyph(6,0)=',self.stage.glyphs.get((6,0)),'Hoshi',h and (h['pos'],h.get('blocked') or h.get('block'),round(h['hp'])),
              'enemies near top-right',[(e['id'],e['name'],[round(v,1) for v in e['pos']]) for e in self.enemies.values() if e['pos'][1]<=1.5 and e['pos'][0]>=5])
    return oe(self)
battle.Battle.engagement=engagement
assess("C",27597)
