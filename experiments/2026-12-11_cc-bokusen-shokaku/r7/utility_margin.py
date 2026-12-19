"""Small logged-time perturbations. These are sensitivity probes, not observations."""
from utility import *

def test(task):
    k,idx,frames,mode=task
    p,obs=thirteen(k) if k in S else seven(k)
    p=dict(p,seed=0)
    a=p['events'][idx]
    a['t']=round(a['t']+frames/30,7)
    if a['t']<0 or any(x['t']>y['t'] for x,y in zip(p['events'],p['events'][1:])):return None
    if k in S:
        b=Trial(p)
        b.mode=mode
        b.fish_cost=2
    else:b=Model(p)
    r=b.run(330 if k in S else obs[-1]['t'])
    return dict(trial=('S' if k in S else 'A')+str(k),index=idx,name=a.get('name',a.get('value')),
                op=a['op'],shift=frames,mode=mode,done=b.done,t=b.t,leak=b.leaks[:1],errors=b.errors[:1],
                outcome=r['outcome'],kills=b.kills)

def aggregate(rows):
    primary=[r for r in rows if r['mode']=='deployment' and r['seed']==0]
    result={}
    for group in ('A','S'):
        runs=[r for r in primary if r['trial'].startswith(group)]
        points=[q for r in runs for q in r['samples']]
        stats={}
        for key in ('dp','slots','kills'):
            diff=[q[key][1]-q[key][0] for q in points if key in q]
            stats[key]=dict(n=len(diff),exact=diff.count(0),within_one=sum(abs(x)<=1 for x in diff),
                           mae=mean(map(abs,diff)),bias=mean(diff),min=min(diff),max=max(diff))
        result[group]=stats
    return result

if __name__=='__main__':
    tasks=list(product(A[:3],[27],range(7),['deployment']))
    tasks+=list(product([27],range(25),(-1,1),('deployment','floor')))
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=[x for x in pool.map(test,tasks) if x is not None]
    summary=aggregate(r6.read(OUT/'utility.json'))
    r6.save(OUT/'utility_margin.json',dict(stats=summary,rows=rows),True)
    print(summary)
    for k in A[:3]:
        print(k,[(x['shift'],x['done'],x['t'],x['outcome']) for x in rows if x['trial']=='A'+str(k)])
    print(Counter((x['mode'],x['outcome'],x['done']) for x in rows if x['trial']=='S27'))
