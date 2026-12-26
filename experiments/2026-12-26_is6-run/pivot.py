"""Refine a resolved opening, changing one deployment/facing or delaying the interrupt."""
from random import Random
from math import dist
from plan import Search, chart, scenarios, load, write, HERE, HZ, TEX
import argparse


def actions(trial,steps,battle,events):
    ch=chart(trial,steps,battle)
    for event in events:
        when,what,name=event[:3]
        if what in ('skill','ver'):
            ch['steps'].append(dict(op='skill',name=name,at=when,by=round(when+5,2),
                              id='use'+str(len(ch['steps'])),when=['ready('+name+')']))
    ch['steps'].sort(key=lambda x:x['at'])
    return ch


def retime(model,plan):
    seq=[]
    paid=0
    for at,name,p,d in plan:
        paid+=model.units[name]['cost']
        earliest=max(seq[-1][0]+.8 if seq else 0,(paid-model.dp0)/model.rate+.6)
        seq.append((round(max(earliest,at),1),name,tuple(p),d))
    return seq


def refine(folder,origin,iterations,seed,guard=False):
    conf=load(HERE/(origin+'.json'))
    sid=conf['candidates'][0]
    cases=scenarios(conf,sid)
    b=cases[0]
    search=Search(cases,seed)
    rng=Random(seed)
    original=retime(b,load(HERE/origin/'report.json')[sid]['steps'])
    def objective(seq):
        if not guard:
            return search.score(seq)
        results=[case.run(seq) for case in cases]
        b_bad=sum(x['reason']!='resolved' for x in results)
        return (b_bad,sum(x['hp_loss'] for x in results), results[0]['loss'],
                sum(x['loss'] for x in results), sum(len(x['deaths']) for x in results),
                len(seq),sum(x['sec'] for x in results))
    starters=[(objective(original),original)]
    tried={tuple(original)}
    for i in range(iterations):
        parent=rng.choice(starters)[1]
        plan=list(parent)
        if i%4==0 and any(q[1]==TEX for q in plan):
            ix=next(j for j,q in enumerate(plan) if q[1]==TEX)
        else:
            ix=rng.randrange(len(plan))
        t,k,p,d=plan[ix]
        empty=[(q,face) for q,face in b.options[k] if all(j==ix or old[2]!=q for j,old in enumerate(plan))]
        if rng.random()<.63:
            if k==TEX:
                paths=[path for (key,_),path in b.tracks.items() if b.es[key].loss>1]
                covering=[o for o in empty if any(dist(o[0],a[:2])<=1.5 for path in paths for a in path[::HZ])]
                empty=covering or empty
            p,d=rng.choice(empty)
        if rng.random()<.55:
            t+=rng.choice([-2,1,2,3,5,8,12] if k==TEX else [-3,-1,1,2,4])
        plan[ix]=(t,k,p,d)
        if len(plan)>conf.get("min_ops",3) and rng.random()<.08:
            del plan[ix]
        if guard:
            if rng.random()<.18 and len(plan)>2:
                j=rng.randrange(len(plan)-1)
                x,y=plan[j:j+2]
                plan[j],plan[j+1]=(x[0],*y[1:]),(y[0],*x[1:])
            if rng.random()<.2:
                plan=[(0,*q[1:]) for q in plan]
        plan=retime(b,plan)
        if tuple(plan) in tried:
            continue
        tried.add(tuple(plan))
        score=objective(plan)
        starters.append((score,plan))
        starters.sort()
        starters=starters[:10]
    score,best=starters[0]
    folder.mkdir(exist_ok=True,parents=True)
    out=[]
    for i,c in enumerate(cases):
        o=c.run(best,True)
        events=o.pop('events')
        if i==0:
            write(folder/(sid+'.events.json'),events)
            write(folder/(sid+'.chart.json'),actions(c,best,folder.name,events))
        out.append(o)
    write(folder/'report.json',{sid:dict(origin=origin,iterations=iterations,seed=seed,unique=len(tried),
                                     steps=best,score=score,results=out,guard=guard)})
    print(score,best)
    for o in out:
        print(o['reason'], o['loss'],o['sec'],o['deaths'][:3],o['leaks'][:2])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('origin')
    p.add_argument('target')
    p.add_argument('--iterations',type=int,default=650)
    p.add_argument('--seed',type=int,default=42615)
    p.add_argument('--guard',action='store_true')
    a=p.parse_args()
    refine(HERE/a.target,a.origin,a.iterations,a.seed,a.guard)
