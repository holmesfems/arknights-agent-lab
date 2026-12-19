"""Use adopted R7 with Run50's historical floor block comparator."""
from joint import Trial,squad,SEEDS,ProcessPoolExecutor,OUT,r6,product,DATA,Counter
def compare(task):
    seed,offset=task
    p=squad.inputs()
    for e in p['events']:
        if e['t']==145.61:
            e['t']=round(e['t']+offset/30,7)
    b=Trial(dict(p,seed=seed))
    b.mode='floor'
    b.fish_cost=2
    points={}
    for t in (143.85,173.1,188.2,190.9,192.9):
        if b.run(330,pause=t) is not b:
            raise ValueError((seed,t,b.errors,b.leaks))
        points[t]=dict(kills=b.kills,top=[(i,e['name'],e['pos'],round(e['hp'],1)) for i,e in b.enemies.items()
                         if e['pos'][1]<2 and not e['hidden']])
    b.run(330,pause=198)
    return dict(seed=seed,offset=offset,points=points,
        kills=[x for x in b.log if x['event']=='kill' and x['id']<len(DATA['spawns'])][23:33],
        events=[x for x in b.log if 170<x['t']<196 and x['event'] in ('burst','capture','cage_heal','block','refresh')])
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(compare,product((50002,*SEEDS),(0,-1,-2))))
    r6.save(OUT/'cage_compare.json',rows,True)
    for f in (0,-1,-2):
        rs=[r for r in rows if r['offset']==f]
        print(f,Counter(tuple(x['kills'] for x in r['points'].values()) for r in rs))
        print(Counter(tuple((x['id'],round(x['t'],2)) for x in r['kills'][7:9]) for r in rs))
