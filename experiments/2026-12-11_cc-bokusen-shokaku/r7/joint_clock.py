"""Replay logged and gauge-aligned swaps, including the following skill."""
from joint import *
from copy import deepcopy
def simulate(task):
    s,p=task
    b=build(50,'world',p,s)
    events=b.plan['events']
    i=next(i for i,e in enumerate(events) if e.get('name')=='イネス' and e['op']=='deploy' and events[i-1].get('name')=='新約エクシア')
    assert events[i+1]['name']=='スズラン'
    b.run(330,pause=145.5)
    out=[]
    for a,z in [(145.61,145.72),(145.56,145.72),(145.56,145.629)]:
        x=deepcopy(b)
        for j,t in ((i-1,a),(i,a),(i+1,z)):
            x.plan['events'][j]['t']=t
        r=x.run(330,pause=173.1)
        y=x.enemies.get(30,{}).get('pos',(None,None))[1] if r is x else None
        if r is x:r=x.run(330)
        out.append(dict(seed=s,profile=p,swap=a,suzu=z,y=y,done=x.done,
                        result=r['outcome'],stop=x.t,leak=x.leaks[:1],errors=x.errors[:1]))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=sum(pool.map(simulate,product((50002,*SEEDS),('base','regular39','air39'))),[])
    r6.save(OUT/'joint_clock.json',rows,True)
    print(Counter((x['profile'],x['swap'],x['suzu'],x['result']) for x in rows))
