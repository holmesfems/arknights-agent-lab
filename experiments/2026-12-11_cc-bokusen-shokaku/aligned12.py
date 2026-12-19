"""V8JP12. Provisional JP calibration. Times in game seconds, not movie times."""
from calibrate10 import *

class Aligned(Curve):
    # One sensitivity branch of v8_fit11, selected for matching JP09/10
    # kill counts and the DP sequence around deployment. See V8JP.md.
    stamp_frames=12
    reach=.3
    spawn_grace=0.
    def __init__(self,p):
        super().__init__(p)
        self.cfg['gate_delay']=.2
    def remove(self,n,why):
        super().remove(n,why)
        # The bench is reordered while SilverAsh is on field. JP12f and
        # reference episode 38 both show S1 ready on Myrtle's return.
        if n==M and ASH in self.units and self.price(n)<=self.units[ASH]['cost']*1.5:
            self.stock_sp.add(n)

def middle(*, cat2=None, cut=True, write=(6,0), it3=71.99, it4=108.38, kt2=106.04,
           bag=123.3, cat3=127.9, retire=120.09, m2=133.45, a2=135.2, **opener):
    p=trial(**dict(dict(cat=33.27,ms=38.33,ios=38.91),**opener))
    e=p['events']
    e.extend([ret(61.07,ASH),dep(61.08,ASC,6,1,'down'),skill(66.15,ASC,2),skill(it3,INES,2)])
    if cat2 is not None:e.append(dev(cat2,'Cat',7,3))
    if cut:
        e.append(dev(97.67,'Knife',9,3))
        if write is not None:e.append(dev(102.02,'Camp',*write))
    e.extend([skill(kt2,KAL,2),skill(it4,INES,2),ret(retire,INES),dep(bag,BAG,6,0),
              dev(cat3,'Cat',9,3),skill(max(bag+5.1,128.5),BAG,3),skill(m2,MANTRA,3),skill(a2,ASC,2)])
    e.sort(key=lambda v:v['t'])
    return p

def sim12(p,seed=0,end=145,model=Aligned):
    return med(p,seed=seed,end=end,model=model)

def flag_stage(*,bagout=136.40,flag=136.55,mout=139.47,ethan=139.55,edir='right',**kw):
    p=middle(**kw)
    p['events'] += [ret(bagout,BAG),dep(flag,M,7,3),skill(flag+.12,M,1),
                    ret(mout,MANTRA),dep(ethan,E,5,0,edir)]
    p['events'].sort(key=lambda v:v['t'])
    return p

def checks(b):
    print(round(b.t,2),b.kills,b.dp,b.deaths,b.leaks,b.errors)
    print([(round(l['t'],2),l.get('id',l.get('targets'))) for l in b.log
           if l['event'] in ['kill','trigger_cat'] and l['t']>90])
    print([(l['t'],l['op'],l.get('id'),l.get('pos')) for l in b.stage.events
           if l['op'] in ('dive','write','extract','surface','steal') and l['t']>90][:10])

if __name__=='__main__':
    for pos in [(9,3),(6,0)]:
        print('Camp',pos)
        checks(sim12(middle(write=pos)))
