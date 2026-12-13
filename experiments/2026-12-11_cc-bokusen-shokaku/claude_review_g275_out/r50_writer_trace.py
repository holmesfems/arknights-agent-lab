"""Trace 挟潮・来 #7: position, attack windups (stop) and hits, 30-40 s, under the front-操戈 ruling."""
import sys, os
sys.argv=['x','35.6','37.2','27597']
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'r50_front_out.py'),encoding='utf8').read().split('rows=[]')[0]
exec(compile(src,'front','exec'))
from model import battle
from study import assess
print('cfg windup', battle.Battle.__init__ and None)
ad=battle.Battle.advance
def advance(self,dt):
    e=self.enemies.get(7)
    if e and 30<=self.t<=39.5 and round(self.t*10)%2==0:
        print(f"t={self.t:5.2f} pos=({e['pos'][0]:.2f},{e['pos'][1]:.2f}) next={e.get('next',0):.2f} stop={e.get('stop',0):.2f} swing={[u['name'] for u in e.get('swing',[])]} r={e['radius']} interval={e['interval']}")
    return ad(self,dt)
battle.Battle.advance=advance
rec=battle.Battle.record
def record(self,ev,**kw):
    rec(self,ev,**kw)
    if 25<=self.t<=40 and (kw.get('id')==7 or kw.get('source')=='挟潮・来'): print(f"   {self.t:5.2f} {ev} {kw}")
battle.Battle.record=record
b=None
assess("C",27597)
