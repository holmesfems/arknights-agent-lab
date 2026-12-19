"""Sensitivity of the recorded JP entry to a shield lost before the coin attack.
Calibration plans only. Full-board wins have a different denominator.
"""
from bag22 import *
class OnPrint(S2):
    soldier_start=None
class AtEvent(S2):
    soldier_start=('enemy_10164_tjgxb',5/30)
class HalfMove(S2):
    soldier_start=('enemy_10164_tjgxb',18/30)
    absorb_contact=False
class R7wait(S2):
    soldier_start=('enemy_10164_tjgxb',42/30)
    absorb_contact=False
models=(OnPrint,AtEvent,HalfMove,R7wait)
def face22(k):
    mi,slot,hold,seed=k
    t=round(hold+4.31,2)
    p=equip(run21(silver=151.25,hold=hold,et=t,bind=t+21.25,leave=hold+8.39),slot)
    b=sim16(p,seed,222,models[mi])
    take=[(l['t'],l['name'],l['source'])for l in b.log if l['event']=='shield_source' and l['t']>100]
    stamp=[l['t']for l in b.log if l['event']=='coin'and l['id']==31 and l['target']==BAG]
    return dict(v=k,shields=take,shots=stamp,k=b.kills,t=round(b.t,2),err=b.errors[:1],loss=b.deaths,leak=b.leaks[:1])
if __name__=='__main__':
    jobs=list(product(range(len(models)),(2,3),(136.35,137.93),range(12)))
    with ProcessPoolExecutor(6) as ex:rows=list(ex.map(face22,jobs))
    save('v8_coins22',rows)
    for mi,slot,hold in product(range(len(models)),[2,3],[136.35,137.93]):
        sub=[r for r in rows if r['v'][:3]==(mi,slot,hold)]
        print(mi,slot,hold,Counter((len(x['shots']),int(x['t']//10)*10)for x in sub),max(x['t']for x in sub))
