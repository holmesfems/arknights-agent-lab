"""Shift the simultaneous Exusiai retreat and Ines deployment together, in frames."""
from joint import *
from copy import deepcopy
def study(task):
    seed,profile=task
    b=build(50,'world',profile,seed)
    events=b.plan['events']
    i=next(i for i,e in enumerate(events) if e['op']=='deploy' and e['name']=='イネス' and events[i-1].get('name')=='新約エクシア')
    t=events[i]['t']
    assert events[i-1]['op']=='retreat' and events[i-1]['t']==t
    b.run(330,pause=t-.1)
    rows=[]
    for f in (-2,-1,0,1):
        x=deepcopy(b)
        for j in (i-1,i):
            x.plan['events'][j]['t']=round(t+f/30,7)
        x.run(330,pause=173.1)
        y=x.enemies.get(30,{}).get('pos',(None,None))[1]
        r=x.run(330)
        rows.append(dict(seed=seed,profile=profile,f=f,y=y,result=r['outcome'],stop=x.t,
            done=x.done,errors=x.errors[:1],leak=x.leaks[:1]))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=sum(pool.map(study,product((50002,*SEEDS),('base','regular','regular39'))),[])
    r6.save(OUT/'joint_shift.json',rows,True)
    print(Counter((x['profile'],x['f'],x['result']) for x in rows))
