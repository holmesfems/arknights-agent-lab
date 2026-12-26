"""Branch on early attackers, firing lane and fast-redeploy answer to a stationary caster."""
from itertools import product
from plan import *
from field import DIRECTIONS


def intervention(b):
    options = []
    for items,_,_ in b.m.waves[:1]:
        for tick,key,route in items:
            if key not in b.conf.get('seal',[]):
                continue
            path=b.m.tracks[key,route]
            for j,p in enumerate(path):
                if not p[2] and not p[3] and p[:2] in b.m.legal['MELEE']:
                    for pos,d in b.options[TEX]:
                        if p[:2] in b.areas[TEX,pos,d] and (pos==p[:2] or dist(pos,p[:2])==1):
                            options.append(((tick+j)/HZ+.5,TEX,pos,d))
                    return options
    return options


def refine(conf,base,folder,show=True):
    sid=conf['candidates'][0]
    trials=scenarios(conf,sid)
    b=trials[0]
    branches=[None]+intervention(b)
    def assess(steps):
        res=[m.run(steps,True) for m in trials]
        goals=b.m.goals
        split=[min(dist(pos,q) for q in goals) for r in res for t,event,*info in r['events']
               if event=='derived' for pos in [info[-1]]]
        score=(sum(r['reason']!='resolved' for r in res), max(r['loss'] for r in res),
               sum(r['loss'] for r in res),sum(len(r['deaths']) for r in res),
               sum(a[1]=='seal' for r in res for a in r['events']),
               -min(split,default=0), -round(sum(split)/max(1,len(split)),2),
               sum(r['sec'] for r in res))
        return score
    best=[]
    for extra in branches:
        for a,d in product(DIRECTIONS,repeat=2):
            plan=[]
            paid=0
            for t,k,p,f in sorted(base+([extra] if extra else []),key=lambda row:row[0]):
                paid+=b.units[k]['cost']
                when=max(t,(paid-b.dp0)/b.rate+.6)
                face=a if k==VER else d if k==EY else f
                plan.append((when,k,tuple(p),face))
            # A reaction timed to the observed waiting enemy must have DP available.
            score=assess(plan)
            best.append((score,plan))
    best.sort()
    score,plan=best[0]
    output=dict(trials=len(best),before=assess(base),after=score,plan=plan,
                base_by_heading=[(v,p[0][3],p[1][3]) for v,p in best if len(p)==len(base)])
    write(folder/'branches.json',output)
    write(folder/'revised.chart.json',chart(b,plan,conf['battle']))
    write(folder/'revised.detail.json',[m.run(plan,True) for m in trials])
    if show:
        print(output['before'], score,plan)
    return output


if __name__=='__main__':
    root=HERE/'b03'
    conf=load(HERE/'b03.json')
    conf.update(load(root/'uncertainty.json'))
    base=load(root/'report.json')[conf['candidates'][0]]['steps']
    refine(conf,base,root)
