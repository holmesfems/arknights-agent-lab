"""Counterfactual target-order checks, no changes to movement or actual range."""
from upper_hits import Split,DEST,squad,r6,product,ProcessPoolExecutor
from collections import defaultdict
OPS=(squad.SUZU,squad.TRAG,squad.MANTRA)
class Ties(Split):
    def attack(self,u):
        if u['name'] not in self.reverse or self.t+1e-8<u['next'] or u['active']:
            return super().attack(u)
        groups=defaultdict(list)
        for e in self.visible():
            if e['block'] and self.in_range(e,u):
                groups[e['block']].append(e)
        changed=[]
        try:
            for group in groups.values():
                group.sort(key=lambda e:e['remaining'])
                while group:
                    a=group.pop(0)
                    cluster=[a]
                    while group and group[0]['remaining']-a['remaining']<=self.tol:
                        cluster.append(group.pop(0))
                    values=[e['remaining'] for e in cluster]
                    changed.extend(zip(cluster,values))
                    for e,v in zip(cluster,reversed(values)):
                        e['remaining']=v
            return super().attack(u)
        finally:
            for e,v in changed:e['remaining']=v

def check(task):
    mask,tol,timing=task
    b=Ties(dict(squad.inputs(),seed=0))
    b.reverse=[n for i,n in enumerate(OPS) if mask&(1<<i)]
    b.tol,b.timing=tol,timing
    b.run(330,pause=105.9)
    hp=[(i,b.enemies[i]['hp'],b.enemies[i]['nerve']) for i in (14,15) if i in b.enemies]
    if b.cut is not None:b.run(330,pause=136)
    return dict(reverse=b.reverse,tol=tol,timing=timing,hp=hp,
        kills=[(x['id'],x['source'],x['t']) for x in b.log if x['event']=='kill' and x['id'] in (14,15)],
        targets=[(x['t'],x['name'],x['targets']) for x in b.log if x['event']=='attack' and x['name'] in OPS and 104<x['t']<109],
        caught=next((x['t'] for x in b.log if x['event']=='block' and x['id']==19),None),
        stop=b.t,errors=b.errors[:1],leak=b.leaks[:1])

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(check,product(range(8),(.005,.02),(None,(25,3)))))
    r6.save(DEST/'upper_ties.json',rows,True)
    for x in rows:
        if x['tol']==.005:print(x['reverse'],x['timing'],x['kills'],x['caught'])
