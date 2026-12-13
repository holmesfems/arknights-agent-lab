import sys,os
POST=float(sys.argv[1]); FIRST=sys.argv[2]=='now'
sys.argv=['x','35.6','37.2','27597']
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'r50_front_out.py'),encoding='utf8').read().split('rows=[]')[0]
exec(compile(src,'front','exec'))
from model import battle
from study import assess
import battle_stage
oh=battle.Battle.hostile
def hostile(self,e):
    if FIRST and e['name']=='挟潮・来' and not e.get('_armed'):
        e['_armed']=1; e['next']=min(e.get('next',0),self.t)
    armed="swing" in e and e.get("stop",0)<=self.t+1e-8
    oh(self,e)
    if armed and "swing" not in e and e['name']=='挟潮・来': e["stop"]=self.t+POST
battle.Battle.hostile=hostile
rec=battle.Battle.record
def record(self,ev,**kw):
    rec(self,ev,**kw)
    if self.t<=52 and (kw.get('id') in (7,9,11) and ev in('cancel','burst','capture','death') or (kw.get('source')=='挟潮・来')): print(f"  {self.t:5.2f} {ev} {kw}")
battle.Battle.record=record
olog=battle_stage.Stage._log
def _log(self,t,op,**kw):
    olog(self,t,op,**kw)
    if op=='write' and t<60: print(f"  {t:5.2f} WRITE {kw}")
battle_stage.Stage._log=_log
r=assess("C",27597); print('RESULT',r['prefix'],r['kills'],round(r['end'],2))
