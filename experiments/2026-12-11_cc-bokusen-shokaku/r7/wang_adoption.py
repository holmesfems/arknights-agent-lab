"""Compare the adopted coin clock with archived offline experiments."""
from run50_mid import Trial,squad,SEEDS,DEST,r6,ProcessPoolExecutor
from model import Model,OUT
from run50 import make
from collections import Counter
import json

def summary(b,limit):
    result=b.run(limit)
    win=result['outcome']=='VICTORY' and (b.done,b.life,b.kills)==(71,1,57) and not b.errors and not b.leaks
    return dict(outcome=result['outcome'],stop=b.t,done=b.done,life=b.life,kills=b.kills,
                leak=json.loads(json.dumps(b.leaks[:1])),errors=b.errors[:1],win=win)

class Prior(Trial):
    measured_coins=False

def replay(seed):
    rows=[]
    for cls in (Prior,Trial):
        b=cls(dict(squad.inputs(),seed=seed))
        b.mode='floor'
        b.fish_cost=2
        rows.append(summary(b,330))
    return seed,rows

def archive(item):
    name,p=item
    return name,[summary(Model(p,measured_coins=a),210) for a in (False,True)]

if __name__=='__main__':
    plans={p.stem:r6.read(p) for folder in (r6.HERE/'inputs',OUT/'inputs') for p in sorted(folder.glob('*.json'))}
    plans['bridge']=r6.read(r6.HERE/'plans/bridge.json')
    ref={x['seed']:x for x in r6.read(DEST/'wang_windup_check.json')
         if x['period']==51 and x['windup']==18 and x['pause']==19}
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=dict(pool.map(replay,(50002,*SEEDS)))
        old=dict(pool.map(archive,plans.items()))
    diff={seed:[k for k,v in after.items() if ref[seed][k]!=v] for seed,(_,after) in rows.items()}
    changed=[n for n,(a,b) in old.items() if a!=b]
    standard=summary(make(),330)
    print(standard,len(old),changed,{k:v for k,v in diff.items() if v})
    for i in (0,1):
        print(Counter(r[i]['outcome'] for r in rows.values()),[s for s,r in rows.items() if r[i]['win']])
    r6.save(OUT/'wang_adoption.json',dict(standard=standard,branch=rows,archive=old,changed=changed,diff=diff),True)
    assert ref.keys()==rows.keys() and not any(diff.values())
