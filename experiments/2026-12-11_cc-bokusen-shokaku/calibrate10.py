"""Calibration against V8JP07/08/09/10. Never use observations to steer a battle."""
from itertools import product
from kal8 import *

CASES = (
    # cat, Mantra S3, Ines S2, actual at 51 seconds, remaining flyers
    (33.83,38.34,38.92,8,1),
    (32.97,37.00,37.58,6,0),
    (33.27,38.33,38.91,10,0),
)

class Curve(Medic):
    spawn_grace=.3
    resume_edge=True
    slow_at_boom_only=True
    priority=0
    reach=.1
    zone=True
    def __init__(self,p):
        super().__init__(p)
        self.cfg=dict(self.cfg,jump_priority=self.priority,jump_in_area=self.zone)
    def affected(self,e,u):
        if u['name']==MANTRA and u['active']:
            x,y=e['pos']
            a,d=battle.cell((x,y))
            if (a,d) in u['area']:return True
            dx,dy=abs(x-a),abs(y-d)
            x1,y1=a+(1 if x>a else -1),d+(1 if y>d else -1)
            return ((dx+self.reach>=.5 and (x1,d) in u['area'])
                    or (dy+self.reach>=.5 and (a,y1) in u['area'])
                    or ((.5-dx)**2+(.5-dy)**2<=self.reach**2 and (x1,y1) in u['area']))
        return super().affected(e,u)

def run_case(job):
    k,jump,reach,slow,fr,zone,*options=job
    c,m,i,expected,left=CASES[k]
    class Model(Curve):
        priority=jump
        slow_at_boom_only=slow
        boom_frames=fr
    Model.reach=reach
    Model.zone=zone
    if options:
        Model.stamp_frames,gate=options
        Model.spawn_grace=0
        if gate:
            orig=Model.__init__
            def init(s,p):
                orig(s,p)
                s.cfg['gate_delay']=gate/30
            Model.__init__=init
    b=med(trial(cat=c,ms=m,ios=i),end=51.4,model=Model)
    f=sum(x in b.enemies for x in (0,1,2))
    ids=[l['id'] for l in b.log if l['event']=='kill' and l['id']<57]
    return (job,b.kills,f,b.dp,abs(expected-b.kills)+2*abs(f-left),ids)

if __name__=='__main__':
    jobs=list(product(range(3),(0,1),(.1,.2,.3),[False,True],[46],[True],[12,13,14,15,16,17,18],[0,6]))
    with ProcessPoolExecutor(5)as pool: rows=list(pool.map(run_case,jobs,chunksize=4))
    groups={}
    for val in rows:groups.setdefault(tuple(val[0][1:]),[]).append(val)
    save('v8_fit11',rows)
    for u,r in sorted(groups.items(),key=lambda x:sum(t[4] for t in x[1]))[:8]:
        print(u,[t[1:4]for t in r],sum(t[4] for t in r))
