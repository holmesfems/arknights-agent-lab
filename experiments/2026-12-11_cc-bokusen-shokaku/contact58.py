"""V8JP38 vs 39810040170. Test physical separation on block gain.
The halo is visible ~1.85 s after skill selection, not at the start of
the cast. Measure lock / travel separately; see pulse58.py. No replay
data or target ids are read by Space58.
"""
from late57 import *
import math
class Space58(Corner27):
    # Only apply to a moving fish overlapping a human melee unit.
    # Separation is contact geometry; no force, weight or stun.
    floor_radius=None
    opening=0.
    wind=0.
    def cast(self,u):
        super().cast(u)
        if u['name']==KAL:
            u['next']=max(u['next'],self.t+(self.opening if self.t<60 else self.wind))
    def record(self,event,**kw):
        super().record(event,**kw)
        if event!='block':return
        e=self.enemies.get(kw['id'])
        u=self.units.get(kw['name'])
        if not e or not u or u.get('token') or e['name']!='浪裏玄跳':return
        x,y=e['pos'];a,b=u['pos']
        sep=self.floor_radius
        if sep is None:sep=u.get('_body_radius',.25)+e.get('block_width',.2)
        d=math.hypot(x-a,y-b)
        if d>=sep-1.e-6:return
        if d<1e-7:
            old=e.get('_before_move',(x,y))
            dx,dy=old[0]-a,old[1]-b
            if math.hypot(dx,dy)<1e-7:return
            d=math.hypot(dx,dy)
        else:dx,dy=x-a,y-b
        new=(a+dx/d*sep,b+dy/d*sep)
        # For a body inside the operator's cell, the endpoint on that
        # radial line is still in the same cell. Preserve checkpoints.
        if battle.cell(new)!=u['pos']:return
        path=e.get('_path')
        if path and path[-1][0]=='MOVE':
            p=path[-1][1]
            e['remaining']+=math.dist(new,p)-math.dist((x,y),p)
        e.update(pos=new,_before_move=new,_held_at=(u['order'],new))
        self.stage._resume_edge(e)
        self.record('contact_shift',id=e['id'],unit=u['name'],origin=(x,y),dst=new)
class Pulse58(Space58):
    wind=35/30
    opening=35/30
class Mid58(Space58):
    wind=35/30
def plan58(*,hold=False,one=.0,two=77.45,kt=106.34,ka=32.27,kt3=None,iv=None,iv4=None,
           bp=128.06,ba=123.59,bc=127.42,sp=None,ct=(7,3),cat4=None,
           tx1=None,tx2=None,tx3=None,**kw):
    tx=tx1 or 144.87
    tt=tx2 or (154.59 if hold else 149.66)
    off=tx3 or (157.37 if hold else 150.93)
    p=jp54(one=one or 33.27,two=two,kt=kt,kt3=kt3 or max(169.90,kt+64.77),
            t4=cat4 or (172.01 if hold else 171.62),txpre=tx,txcast=tt,txoff=off,
            **dict(dict(eta=161.69,enter=185.42,leave=188.59,ac=190.51),**kw))
    for v in p['events']:
        n=v.get('name');op=v['op'];t=v['t']
        if n==KAL and op=='skill' and t<50:v['t']=ka
        if n==ASH and 49<t<55 and hold:v['t']=61.07
        if n==ASC and t<90 and hold:v['t']+=8.05
        if n==INES and op=='skill':
            if 65<t<90:v['t']=iv or (77.61 if hold else 75.11)
            if 100<t<115:v['t']=iv4 or (109.77 if hold else 108.92)
        if n==BAG and 120<t<134:v['t']=bp if op=='skill' else ba
        if v.get('value')=='Cat':
            if 70<t<90:v['pos']=list(ct)
            if 120<t<130:v['t']=bc
        if n==MANTRA and 34<t<43 and op=='skill'and sp:v['t']=sp
    p['events'].sort(key=lambda v:v['t'])
    return p
def info58(b,verbose=False):
    def q(e):return [round(k,3) for k in e]
    print(hist34(b))
    print([(round(l['t'],2),l.get('target'),q(l['at']))for l in b.log if l['event']=='medic_fire' and 100<l['t']<112],
           [(round(l['t'],2),l['id'],q(l['origin']),q(l['dst']))for l in b.log if l['event']=='contact_shift'])
    if verbose:print([(round(l['t'],2),l['id'],l['name'])for l in b.log if l['event']=='kill' and 36<l['t']<138])
if __name__=='__main__':
    for model in (Space58,Mid58,Pulse58):
        for hold,kt in ((False,104.7),(False,106.34),(True,106.34)):
            print(model.__name__,hold,kt)
            info58(sim16(plan58(hold=hold,kt=kt),0,186,model))
