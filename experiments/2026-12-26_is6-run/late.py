"""Receding-horizon search after a measured wave. Includes a Texas turnover branch."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from math import dist
from pathlib import Path
from time import perf_counter
from fortify import (load,write,HERE,scenarios,store_result,Interception,
                     HOS,PT,KAL,RAI,GUM,ASC,TEX,ZIMA,HZ)


def prepare(conf):
    global contexts, data
    data=conf
    contexts=scenarios(conf,conf['candidates'][0])


def evaluate(plan):
    x=[]
    for c in contexts:
        r=c.run(data['known']+plan)
        ok=r['reason']=='resolved' and r['used']==len(data['known'])+len(plan)
        t=r['boss']['times']
        x.append((int(r['reason']=='invalid'),int(len(t)<3),int(not ok),r['loss'],
                  sum(a[0]>=data['now'] and a[1] in (HOS,PT,KAL) for a in r['deaths']),
                  r['boss']['remaining'] or 0, len(r['deaths']),t[-1] if len(t)==3 else 1000))
    return (sum(r[0] for r in x),sum(r[1] for r in x),sum(r[2] for r in x),
            max(r[3] for r in x),sum(r[3] for r in x),sum(r[4] for r in x),
            sum(r[5] for r in x),sum(r[6] for r in x),round(sum(r[7] for r in x),2),len(plan))


class Planner:
    def __init__(self,conf):
        self.conf=conf
        b=self.b=contexts[0]
        self.map=Interception(contexts,conf['seed'])
        self.rng=self.map.rng
        self.now=conf['now']
        self.when=conf['intercept']
        self.locked={tuple(p) for _,k,p,f in conf['known'] if p and k in conf['field']}
        self.open=b.slots-len(conf['field'])
        self.boss_path=next(v for (k,i),v in b.tracks.items() if k==b.ritual.key)
        self.dest=next(tuple(p) for _,n,p,f in reversed(conf['known']) if n==HOS)
        lane=self.map.choke
        index=lane.index(self.dest)
        self.front=lane[max(index-1,0)]
        self.extra=conf['reserve']
        self.rank={}
        for k in self.extra+self.map.summons:
            self.rank[k]=[]
            for p,f in b.options[k]:
                if p in self.locked:
                    continue
                area=self.map.area[k,p,f]
                score=10*(self.front in area)+6*(self.dest in area)+sum(q in area for q in lane)
                if k==TEX:
                    score+=12*(dist(p,self.front)<1.55)
                if p in b.soil and k in (RAI,ASC):
                    score+=4
                score+=min(3,min(dist(p,v) for v in self.locked))
                if not b.units[k].get('summon') and k!=TEX:
                    score-=2*sum(dist(p,v)<=1 for v in self.locked)
                self.rank[k].append((score,p,f))
            self.rank[k].sort(reverse=True)

    def pick(self,k,locked,focus=None):
        choices=[x for x in self.rank[k] if x[1] not in locked]
        if focus:
            choices.sort(key=lambda x:(dist(x[1],focus)>1.45,focus not in self.b.areas[k,x[1],x[2]],dist(x[1],focus)))
        count=len(choices) if self.rng.random()<.07 else min(9,len(choices))
        _,p,f=choices[int(self.rng.random()**2.1*count)]
        return list(p),f

    def propose(self):
        rng=self.rng
        names=rng.sample(self.extra,rng.randint(1,min(self.open,len(self.extra))))
        if RAI in names:
            names+=self.map.summons[:rng.randrange(len(self.map.summons)+1)]
        plan=[]
        occupied=set(self.locked)
        for k in names:
            p,d=self.pick(k,occupied)
            when=rng.choice(self.conf['times'].get(k,self.conf['times']['default']))
            if self.b.units[k].get('summon'):
                when=max(when,next(t for t,n,*rest in plan if n==RAI)+1,
                         max([t+5.4 for t,n,*rest in plan if n in self.map.summons] or [0]))
            occupied.add(tuple(p))
            plan.append([round(when,1),k,p,d])
        return sorted(plan)

    def mutate(self,seed):
        rng=self.rng
        plan=list(seed)
        i=rng.randrange(len(plan))
        t,n,p,d=plan[i]
        if rng.random()<.68:
            p,d=self.pick(n,{tuple(v[2]) for j,v in enumerate(plan) if i!=j})
        if rng.random()<.6:
            t=rng.choice(self.conf['times'].get(n,self.conf['times']['default']))
        plan[i]=[t,n,p,d]
        if len(plan)>1 and n!=RAI and rng.random()<.1:
            del plan[i]
        return sorted(plan)


def run(conf,out,workers):
    prepare(conf)
    out.mkdir(exist_ok=True,parents=True)
    q=Planner(conf)
    print('available slots',q.open,'intersection',q.front,'blocker',q.dest,flush=True)
    start=perf_counter()
    found={}
    leaders=[]
    with ProcessPoolExecutor(workers,initializer=prepare,initargs=(conf,)) as pool:
        while len(found)<conf['budget']:
            plans={}
            if not found:
                plans['[]']=[]
            for attempt in range(2000):
                if len(plans)>=min(24,conf['budget']-len(found)):
                    break
                p=q.propose() if not leaders or q.rng.random()<.55 else q.mutate(q.rng.choice(leaders)[1])
                if str(p) not in found:
                    plans[str(p)]=p
            if not plans:
                break
            for proposal,score in zip(plans.values(),pool.map(evaluate,plans.values())):
                found[str(proposal)]=(score,proposal)
                if proposal and not score[0]:
                    leaders.append((score,proposal))
            leaders.sort(key=lambda pair:pair[0])
            leaders=leaders[:12]
            print(len(found),round(perf_counter()-start,2),leaders[0][0],flush=True)
    order=sorted(found.values(),key=lambda pair:pair[0])
    best=order[0]
    write(out/'leaders.json',order[:12])
    with (out/'scan.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['invalid','boss_failure','failed','worst','loss','core_deaths','remaining','deaths','sum_final','count','steps'])
        for score,seq in found.values():
            w.writerow([*score,seq])
    print('new steps',best[1])
    store_result(conf,contexts,conf['known']+best[1],out,
                 dict(score=best[0],held=found['[]'][0],seed=conf['seed'],unique=len(found)))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('case',type=Path)
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    run(load(args.case),args.out or args.case.with_suffix(''),args.jobs)
