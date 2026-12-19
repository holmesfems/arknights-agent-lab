"""Flight and spawn timing grid. Use JP shots for validation only."""
from timing18 import *
def form19(**kw):
    return plan17(**dict(dict(kt=105.48,bagout=136.36,flag=136.37,flagcast=136.5,
        bind=162.46,kt3=170.68,cat4=172.35,stop=186.98,ip=187.11),**kw))
class Gates(Timed):
    gates=(0,6)
    def __init__(self,p):
        super().__init__(p)
        self.cfg.update(gate_delay=self.gates[0]/30,fly_gate=self.gates[1]/30)
def measure19(key):
    g,f,r,z,km=key
    class Opt(Gates):
        gates=g,f
        reach=r
        zone=z
        radius=km
    p=form19()
    b=sim16(p,0,210,Opt)
    times=[43.78,58.7,98.1,121.1,134.8,139.4,149.8,172.3,185.2,195,206]
    kills={l['id']:l['t']for l in b.log if l['event']=='kill'and l['id']<57}
    ks=[sum(t<=s+.01 for t in kills.values())for s in times if s<b.t]
    dp=[a['before']['dp']for a in b.actions if a['action']['t']in (97.67,121.23,136.36)]
    cost=sum(abs(u-v) for u,v in zip(ks,[7,10,15,16,20,20,21,23,25,26,28]))+12*(6-min(6,len(ks)))
    cost+=sum(abs(u-v)*.6 for u,v in zip(dp,[18,25,2]))+sum(kills.get(i,999)>135 for i in (20,21,23))*4
    return dict(params=key,err=[v['reason']for v in b.errors],dead=b.deaths,k=ks,dp=dp,t=round(b.t,3),cost=round(cost,2),
        cat=[l['targets'] for l in b.log if l['event']=='trigger_cat'],leaks=b.leaks)
if __name__=='__main__':
    jobs=list(product([0,3,6,9,12],[0,3,6,9],(.1,.25,.3),[False],[1.5,1.7]))
    with ProcessPoolExecutor(5)as ex:rows=list(ex.map(measure19,jobs))
    save('v8_gate19',rows)
    print(Counter(int(r['t'])for r in rows))
    for r in sorted(rows,key=lambda r:r['cost'])[:3]:print(r)
