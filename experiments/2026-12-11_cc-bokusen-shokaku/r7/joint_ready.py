"""Nearest 30 Hz times to native readings. Verify the 85 s cycle against the first activation."""
from joint import *
def run(seed):
    b=build(50,'world','regular39',seed)
    events=b.plan['events']
    i=next(i for i,e in enumerate(events) if e.get('name')=='イネス' and e['op']=='deploy' and events[i-1].get('name')=='新約エクシア')
    a,z=(round(round(t*30)/30,7) for t in (145.629,145.697))
    for j,t in ((i-1,a),(i,a),(i+1,z)):
        events[j]['t']=t
    r=b.run(330)
    return dict(seed=seed,swap=a,suzu=z,result=r['outcome'],errors=b.errors[:1],leak=b.leaks[:1],done=b.done)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:rows=list(pool.map(run,(50002,*SEEDS)))
    r6.save(OUT/'joint_ready.json',rows,True)
    print(Counter(x['result'] for x in rows))
