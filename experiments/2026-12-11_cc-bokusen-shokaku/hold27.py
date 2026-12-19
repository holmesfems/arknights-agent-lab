"""JP V8: compare the three actual vanguard options in front of the fish.
Separate a soldier contact hypothesis from the unmodified flight model.
"""
from contact26 import *
class Stock27(OnPrint):
    # JP25 flag2, field4: enhanced Bagpipe redeployment. JP25 field4
    # shows Ash at about five seconds remaining, before the 150.83 deploy.
    def __init__(self,p):
        super().__init__(p)
        if not self.video:
            for a in self.spec[ASH]:a['cd']=68
    def remove(self,n,why):
        super().remove(n,why)
        if ASH in self.units and n==BAG and self.price(n)<=1.5*self.units[ASH]['cost']:
            self.stock_sp.add(n)
class Corner27(Stock27):
    # At one corner a soldier leaves and immediately re-enters the range
    # of Ines. Try an expanded contact circle only for her attacks on them.
    # Do not use this for her passive slow, the cat or any other ability.
    ri=.30
    def in_range(self,e,u):
        if u['name']==INES and e['name']=='操戈':
            x,y=e['pos']
            return any(max(0,abs(x-a)-.5)**2+max(0,abs(y-b)-.5)**2<=self.ri**2+1e-8 for a,b in u['area'])
        return super().in_range(e,u)
def plan27(*,unit=3,hold=136.36,kt=105.48,bt=123.59,m=131.20,a=133.41,b3=128.05,tc=131.65,
           cc=126.55,ee=None,exit3=None,silver=150.33,c4=172.33,late=None,**kw):
    et=ee or round(hold+4.31,2)
    p=v25(**dict(dict(slot=3 if unit==3 else 2,iv=75.11,hold=hold,kt=kt,bt=bt,c3=cc,m=m,a=a,b3=b3,
        et=et,end=exit3 or min(141.2,et-.5),early2=silver,c4=c4,late=late or kt+64.66),**kw))
    if unit==T:
        for v in p['events']:
            if v.get('name')==BAG and 110<v['t']<150:v['name']=T
        p['events'].append(skill(tc,T,2))
    p['events'].sort(key=lambda v:v['t'])
    return p
def measure27(k):
    vanguard,kt,hold,b3,m,seed=k
    p=plan27(unit=vanguard,kt=kt,hold=hold,b3=b3,m=m,a=m+1.66,tc=b3)
    b=sim16(p,seed,229,Corner27)
    d=outcome23(b,k)
    d.update(ts=[(l['id'],round(l['t'],2))for l in b.log if l['event']=='block' and l['t']>120 and l['name']in (BAG,T)],
      key=[(i,round(b.enemies[i]['hp']))for i in (20,21,23,24,25,29)if i in b.enemies],
      used=[round(l['t'],2) for l in b.log if l['event']=='coin' and l.get('id')==31])
    return d
def rank27(r):
    return (not r['e'],r['birds'],not r['key'],r['t'],r['k'])
if __name__=='__main__':
    jobs=[v for v in product((2,3,T),(105.48,106.27),(136.36,138.23),
            (127.91,128.42,130.56,132.68),(131.2,132.44),range(6))if v[0]!=2 or v[3]==127.91]
    with ProcessPoolExecutor(6)as pool:rows=list(pool.map(measure27,jobs,chunksize=2))
    save('v8_hold27',rows)
    for x in (2,3,T):
        sub=[r for r in rows if r['v'][0]==x]
        print(x,len(sub),Counter(int(r['t']//10) for r in sub),Counter(r['early']for r in sub))
        print(max(sub,key=rank27))
