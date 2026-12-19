"""Isolate the effect of adopted coin rules on archived scripts."""
from model import Model, OUT, r6
from concurrent.futures import ProcessPoolExecutor

def run(pair):
    name,plan=pair
    result={}
    for legacy in (True,False):
        b=Model(plan,measured_coins=False,enemy_cancel_f={},legacy_coins=legacy)
        r=b.run(210)
        result['before' if legacy else 'after']=dict(outcome=r['outcome'],t=round(b.t,4),done=b.done,kills=b.kills,
                                                     error=b.errors[:1],leak=b.leaks[:1])
    return name,result

if __name__=='__main__':
    plans={p.stem:r6.read(p) for folder in (r6.HERE/'inputs',OUT/'inputs') for p in sorted(folder.glob('*.json'))}
    plans['bridge']=r6.read(r6.HERE/'plans/bridge.json')
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=dict(pool.map(run,plans.items()))
    r6.save(OUT/'coin_adoption.json',rows,True)
    for name,r in rows.items():
        a,b=r.values()
        if a!=b:print(name,[(x['outcome'],x['t'],x['done']) for x in (a,b)])
    print(len(rows))
