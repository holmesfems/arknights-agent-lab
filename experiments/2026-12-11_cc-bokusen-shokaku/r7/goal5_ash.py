"""Run50 SilverAsh line and contract order ablation. All comparisons are strict."""
from goal5_run50 import Trial,squad,read,DEST,SEEDS,ProcessPoolExecutor,dump
from itertools import product
from collections import Counter
from statistics import mean

PROFILES=dict(old=dict(ash_line=False,defense_order='percent_first'),
              line=dict(defense_order='percent_first'),
              defense=dict(ash_line=False),both={},global_first=dict(defense_order='global_first'),
              track=dict(ash_track=True),grouped=dict(enemy_stack='grouped'),multiply=dict(enemy_stack='multiply'))

def one(task):
    key,seed,offset=task
    p=squad.inputs()
    if offset:
        for a in p['events']:
            if a['t']==145.61:a['t']=round(a['t']+offset/30,7)
    b=Trial(dict(p,model=PROFILES[key],seed=seed))
    b.mode='floor';b.fish_cost=2
    result=b.run(330,samples=[19.1,24.259,24.36,28.5])
    kills=[x['t'] for x in b.log if x['event']=='kill' and x['id']<len(squad.DATA['spawns'])]
    hud=read(DEST/'hud.json')
    errors=[round(max(0,t-h['hi'],h['lo']-t),4) for h,t in zip(hud,kills)]
    return dict(profile=key,seed=seed,offset=offset,outcome=result['outcome'],end=b.t,done=b.done,
        leaks=b.leaks[:1],errors=b.errors[:1],kills=kills,near=sum(d<=.5 for d in errors),
        mae23=round(mean(errors[:23]),4) if len(errors)>=23 else None,
        hp=[[x['t'],*(x['enemies'].get(str(i),{}).get('hp') for i in (1,4))] for x in b.frames[:4]],
        links=[(e['t'],e['name']) for e in b.log if e['event']=='ash_link'],
        contact=[round(x['t'],4) for x in b.log if x['event']=='ash_contact' and x['target']==4],
        ines=[x['amount'] for x in b.log if x['event']=='hit' and x['target']==1 and x['source']=='イネス'])

if __name__=='__main__':
    seeds=[50002,*SEEDS]
    tasks=list(product(PROFILES,seeds,[0]))+list(product(['old','both'],seeds,[-2]))
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(one,tasks))
    dump('ash_compare.json',rows)
    for k,o in dict.fromkeys((r['profile'],r['offset']) for r in rows):
        rs=[r for r in rows if r['profile']==k and r['offset']==o]
        print(k,o,Counter(r['outcome'] for r in rs),round(mean([r['mae23'] for r in rs if r['mae23'] is not None] or [0]),3),
              mean(r['near'] for r in rs),rs[1]['hp'],rs[1]['contact'])
