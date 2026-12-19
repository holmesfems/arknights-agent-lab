"""JP 28-30. Vary only Ethan passive, fixing skill and other RNG streams.
Runs stop at t184, so the denominator here cannot measure full clears.
"""
from steal31 import *
class Isolate33(Corner27):
    def __init__(self,p):
        super().__init__(dict(p,seed=0))
        self.passive=random.Random(p['seed']+123000)
        self.active=random.Random(801)
    def hit(self,n,e,atk,kind,ignore=0):
        if n!=E or E not in self.units:return super().hit(n,e,atk,kind,ignore)
        saved=self.rng
        self.rng=self.active if self.units[E]['active'] else self.passive
        try:return super().hit(n,e,atk,kind,ignore)
        finally:self.rng=saved
def jp33(n=29,ts=156.53,tx=159.28,**kw):
    opt=dict(m=132.58,a=134.22) if n==29 else dict(exit3=139.46,ee=140.58)
    if n==30:opt.update(kc=None,silver=tx+.04)
    p=bait30(**dict(opt,**kw))
    if n==30:
        p['events'].extend([dep(150.82,T,3,0),skill(ts,T,2),ret(tx,T)])
        p['events'].sort(key=lambda v:v['t'])
    return p
def bindTrial(pair):
    n,seed=pair
    p=jp33(n)
    b=sim16(p,seed,184,Isolate33)
    z=next(v['t']for v in p['events']if v.get('name')==E and v['op']=='skill')
    return dict(n=n,seed=seed,t=round(b.t,3),k=b.kills,err=b.errors[:1],leak=b.leaks[:1],
        s2=z,bind=[(l['id'],round(l['t'],2))for l in b.log if l['event']=='ethan_bind' and l['t']<z and l['id']<57],
        died=[(l['name'],round(l['t'],2))for l in b.deaths])
def brief33(rows):
    for n in sorted(set(v['n']for v in rows)):
        q=[v for v in rows if v['n']==n]
        print(n,len(q),'errors',sum(bool(v['err']) for v in q),'to skill / t170 / t184',
            [sum(v['t']>=(v['s2'] if z==0 else z) and not v['err']for v in q)for z in (0,170,184)],
            'leaks',Counter(v['leak'][0].get('id')for v in q if v['leak']))
        print(Counter((sum(i==19 for i,t in v['bind']),v['t']>=v['s2'],v['t']>=184)for v in q))
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(6)as ex:
        for r in ex.map(bindTrial,product([29,28,30],range(128)),chunksize=2):
            rows.append(r)
            if not len(rows)%64:save('v8_bind33',rows)
    save('v8_bind33',rows)
    brief33(rows)
