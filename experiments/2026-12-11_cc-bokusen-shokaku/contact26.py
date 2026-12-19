"""Joint sensitivity at the corner between (8,5) and (7,4).
Apply one acquisition radius to all targets for all units; distinguish 
an unresolved contact delay from a change of the physical body itself.
"""
from flock25 import *
class Touch26(OnPrint):
    reach26=.2
    aura_body=True
    entry_circle=True
    def __init__(self,p):
        super().__init__(p)
        self.cfg['reach']=self.reach26
def make26(k):
    r,fr,radius,ar,k0=k
    class Var(Touch26):
        reach26=r
        soldier_start=('enemy_10164_tjgxb',fr/30)if fr else None
        aura_body=ar
        def __init__(self,p):
            super().__init__(p)
            self.stage.absorb_radius=radius
    return Var
def check26(k):
    p=v25(iv=75.11) if k[4] else plan23(end3=141.26,ee=142.47,ash2=150.83)
    b=sim16(p,0,216,make26(k))
    o=outcome23(b,k)
    o.update(bind=next((l['t']for l in b.log if l.get('target')==20 and l.get('source')==INES),0),
       dp=[a['before']['dp']for a in b.actions if a['action']['t']in(98.15,121.23,123.03,138.23,150.83)],
       counts=[v for t,v in intervals(b)],
       cat=[l['targets']for l in b.log if l['event']=='trigger_cat' and l['t']>108])
    return o
if __name__=='__main__':
    jobs=list(product([.1,.15,.2,.25,.30],[0,9,18,30,36,42],[.8,.9],[True,False],[0,1]))
    with ProcessPoolExecutor(6)as pool:rows=list(pool.map(check26,jobs,chunksize=1))
    save('v8_contact26',rows)
    for flag in (0,1):
        s=[l for l in rows if l['v'][4]==flag and not l['e']]
        print(flag,len(s),Counter(int(l['bind'])for l in s), Counter(l['birds']for l in s))
        print(sorted(s,key=rate24,reverse=True)[:1])
