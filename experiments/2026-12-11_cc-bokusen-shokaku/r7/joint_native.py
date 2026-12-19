from joint import *
def native(task):
    s,p=task
    b=build(50,'world',p,s)
    events=b.plan['events']
    i=next(i for i,e in enumerate(events) if e.get('name')=='イネス' and e['op']=='deploy' and events[i-1].get('name')=='新約エクシア')
    assert events[i+1]['name']=='スズラン'
    for j,t in ((i-1,145.629),(i,145.629),(i+1,145.697)):
        events[j]['t']=t
    r=b.run(330,pause=173.1)
    y=b.enemies.get(30,{}).get('pos',(None,None))[1] if r is b else None
    if r is b:r=b.run(330)
    return dict(seed=s,profile=p,y=y,done=b.done,result=r['outcome'],stop=b.t,leak=b.leaks[:1],errors=b.errors[:1])
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(native,product((50002,*SEEDS),('base','regular39','air39'))))
    r6.save(OUT/'joint_native.json',rows,True)
    print(Counter((x['profile'],x['result']) for x in rows))
