"""Search for a defensible interception and a second line using raw trajectories.

There are no fixed placement coordinates. Positions before/after the warp, ability
ranges and cells that can be attacked by an earlier pass enter the proposal bias.
"""
import argparse
import csv
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import dist
from pathlib import Path
from random import Random
from time import perf_counter
from plan import scenarios, Search, HZ, HERE, load, write
from pivot import actions
from predict import EY,HOS,ZIMA,KAL,RAI,GUM,TEX,VER
from support import PT
from climate import offsets
from ambusher import ASC
from field import footprint


class Interception:
    def __init__(self,cases,seed):
        self.cases=cases
        self.b=b=cases[0]
        self.rng=Random(seed)
        self.search=Search(cases,seed)
        self.summons=[k for k,u in b.units.items() if u.get('summon')]
        self.path=Counter()
        self.entry=[]
        self.goal=[]
        self.exposed=Counter()
        self.hazards=[]
        for c in cases:
            for (k,r),path in c.tracks.items():
                if k!=c.ritual.key:
                    continue
                pivot=max((i+1 for i,p in enumerate(path) if p[2]),default=max(0,len(path)-18*HZ))
                last=[p[:2] for p in path[pivot:]]
                self.path.update(last)
                self.entry.append(next(t/HZ for w in c.m.waves for t,key,ix in w[0] if key==k and ix==r)+pivot/HZ)
                self.goal.append(last[-1])
                first={p[4:] for p in path[:pivot] if not p[2]}
                for cell in c.m.terrain:
                    if any(dist(cell,p)<=c.ritual.spec.radius+.1 for p in first):
                        self.exposed[cell]+=1
        self.intercept=[p for p in self.path if p in b.m.legal['MELEE'] and p not in b.reserved]
        self.choke=sorted(self.intercept,key=lambda p:-min(dist(p,q) for q in self.goal))
        if not self.choke:
            raise ValueError('no candidate intercept')
        self.early=Counter()
        for items,_,_ in b.m.waves[:1]:
            for t,k,i in items:
                if b.es[k].loss<=1 and t/HZ<60 and t>0:
                    self.early.update([p[:2] for p in b.tracks[k,i] if not p[2]])
        self.area={}
        for k,opts in b.options.items():
            for p,d in opts:
                key={KAL:'y-11',ZIMA:'2-5',PT:'y-7'}.get(k)
                self.area[k,p,d]=footprint(p,d,offsets(key)) if key else b.wide.get((k,p),b.areas[k,p,d])

    def pick(self,rank,first=False):
        rank.sort(reverse=True)
        if first or len(rank)<=1:
            return rank[0]
        n=len(rank) if self.rng.random()<.045 else min(5,len(rank))
        return rank[int(self.rng.random()**2.5*n)]

    def recipe(self,index):
        rng=self.rng
        b=self.b
        front=self.choke[0] if not index or rng.random()<.62 else rng.choice(self.choke)
        safety=(1.9 if not index else rng.choice([.5,1,1.7,2.5]))
        post={}
        # Give a high-block unit priority on the route, then look for adjacent attackers.
        def add(k):
            ranked=[]
            for p,d in b.options[k]:
                if any(p==q[0] for q in post.values()):
                    continue
                reg=b.areas[k,p,d]
                zone=self.area[k,p,d]
                score=sum(q in zone for q in self.intercept)*1.5+sum(q in reg for q in self.intercept)
                score+=.8*sum(self.early[q] for q in reg)/max(1,max(self.early.values(),default=0))
                score+=5*(front in reg)+4*(front in zone)
                if k in (HOS,ZIMA):
                    score+=10*(p==front)+4*(p in self.intercept)+2*(p not in b.ritual.mark)
                if k==GUM:
                    score+=7*(p in b.ritual.mark and p in self.intercept)
                    score+=sum(3 for q,_ in post.values() if dist(p,q)<1.45)
                if k==TEX:
                    score+=5*(dist(front,p)<=1.5)
                if k==ASC:
                    score+=sum(5 for q in self.intercept if q in reg)-4*(p in self.intercept)
                if k in (KAL,PT):
                    score+=sum(3*(q in reg)+1.5*(q in zone) for q,_ in post.values())
                if k==EY:
                    score+=4*(front in zone)
                score-=safety*6*self.exposed[p]/len(self.cases)
                if b.units[k].get('summon'):
                    score+=1.5*sum(q in reg for n,(q,_) in post.items() if b.units[n].get('summon'))
                ranked.append((score,p,d))
            if ranked:
                _,p,d=self.pick(ranked,index==0)
                post[k]=p,d
        block=[HOS,ZIMA]
        if index and rng.random()<.46:
            block.reverse()
        heal=[PT,KAL]
        if index and rng.random()<.5:
            heal.reverse()
        for k in block+[GUM]+heal+[EY,RAI]:
            add(k)
        if self.b.conf.get('ambusher'):
            add(ASC)
        elif not index or rng.random()<.76:
            add(TEX)
        elif rng.random()<.6:
            add(VER)
        for k in self.summons[:rng.randint(0,len(self.summons)) if index else 2]:
            add(k)
        order=[ZIMA,PT,HOS,KAL,EY,GUM,RAI,TEX,VER]+self.summons
        if self.b.conf.get('ambusher'):
            order[7:9]=[ASC]
        if index:
            start=rng.choice([HOS,ZIMA,EY,RAI,KAL,ZIMA])
            order.remove(start)
            order.insert(0,start)
            for _ in range(rng.randrange(1,5)):
                i,j=rng.sample(range(1,8),2)
                order[i],order[j]=order[j],order[i]
        return self.schedule([(k,*post[k]) for k in order if k in post])

    def schedule(self,posts):
        paid,t,owner,previous=0,0,False,-100.
        steps=[]
        if self.b.conf.get('preserve'):
            # Delay exposed allies until after the centre is clear. Keep the
            # summon owner ahead of its tokens and honour the observed budget.
            posts=sorted(posts,key=lambda x:2 if x[0] in self.summons else int(bool(self.exposed[x[1]])))
        for k,p,d in posts:
            if self.b.units[k].get('summon'):
                if not owner:
                    continue
                t=max(t,previous+5.4)
            if k==RAI:
                owner=True
            paid+=self.b.units[k]['cost']
            t=max(t+1,(paid-self.b.dp0)/self.b.rate+.6)
            if self.exposed[p] and (self.b.units[k].get('summon') or self.b.conf.get('preserve')):
                # The last approach is visible after the boss leaves the centre.
                t=max(t,max(self.entry)-5)
            if self.b.units[k].get('summon'):
                previous=t
            steps.append((round(t,1),k,p,d))
        return steps

    def mutate(self,steps):
        rng=self.rng
        posts=[(k,p,d) for _,k,p,d in steps]
        i=rng.randrange(len(posts))
        k,p,d=posts[i]
        mode=rng.random()
        if mode<.25:
            j=rng.randrange(len(posts))
            if self.b.units[k]['position']==self.b.units[posts[j][0]]['position']:
                v,q,f=posts[j]
                posts[i]=k,q,f if (k,q,f) in self.b.areas else self.b.options[k][0][1]
                posts[j]=v,p,d if (v,p,d) in self.b.areas else self.b.options[v][0][1]
            else:
                posts[i],posts[j]=posts[j],posts[i]
        elif mode<.35 and (k in (GUM,TEX,VER,RAI) or k in self.summons):
            del posts[i]
        else:
            free=[(q,f) for q,f in self.b.options[k] if not any(x==q and v!=k for v,x,_ in posts)]
            cand=[(q,f) for q,f in free if q==p or self.choke[0] in self.area[k,q,f] or q in self.path]
            q,f=rng.choice(cand if cand and rng.random()<.89 else free)
            posts[i]=k,q,f
        return self.schedule(posts)


def fitness(results,plan):
    failures=sum(r['reason']!='resolved' for r in results)
    breach=sum(len(r['boss']['times'])<3 for r in results)
    losses=[r['loss'] for r in results]
    deaths=[sum(not a[1].startswith('サントラ') for a in r['deaths']) for r in results]
    return (breach,failures,sum(r['hp_loss'] for r in results),max(losses),sum(losses),
            sum(deaths),sum(len(r['deaths']) for r in results),sum(r['sec'] for r in results)//20,len(plan))


def init(conf):
    global trials
    trials=scenarios(conf,conf['candidates'][0])


def evaluate(plan):
    results=[b.run(plan) for b in trials]
    return fitness(results,plan)


def store_result(conf,cases,steps,folder,extra):
    folder.mkdir(exist_ok=True,parents=True)
    results=[]
    for j,c in enumerate(cases):
        r=c.run(steps,True)
        events=r.pop('events')
        if not j:
            write(folder/'events.json',events)
            write(folder/'initial.chart.json',actions(c,steps,conf['battle'],events))
        results.append(dict(draw=c.m.draw,total=c.m.count,**r))
        print(j,c.m.draw,r['reason'],r['loss'],r['boss']['times'],r['sec'],r['deaths'][:5])
    write(folder/'report.json',dict(**extra,steps=steps,results=results))


def solve(conf,folder,jobs=1):
    init(conf)
    search=Interception(trials,conf['seed'])
    rng=search.rng
    queue=[]
    saved={}
    folder.mkdir(exist_ok=True,parents=True)
    baseline=search.search.sequence([ZIMA,HOS,PT,KAL,EY,RAI,GUM,TEX],False)
    store_result(conf,trials,baseline,folder/'static',dict(method='coverage'))
    tic=perf_counter()
    pool=ProcessPoolExecutor(jobs,initializer=init,initargs=(conf,)) if jobs>1 else None
    try:
        budget=conf['budget']
        while len(saved)<budget:
            chunk=[]
            for attempt in range(1000):
                i=len(saved)+len(chunk)
                proposal=(search.recipe(i) if not queue or rng.random()<.43 else
                          search.mutate(rng.choice(queue)[1]))
                if tuple(proposal) not in saved and proposal not in chunk:
                    chunk.append(proposal)
                if len(chunk)>=min(24,budget-len(saved)):
                    break
            for seq,score in zip(chunk,(pool.map if pool else map)(evaluate,chunk)):
                queue.append((score,seq))
                saved[tuple(seq)]=score
            queue.sort()
            queue=queue[:10]
            print('tried',len(saved),round(perf_counter()-tic,1),queue[0][0],flush=True)
    finally:
        if pool:
            pool.shutdown()
    score,best=queue[0]
    write(folder/'frontier.json',queue)
    with (folder/'search.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['index','breach','failed','hp','worst','loss','deaths','all','time_bin','steps'])
        for i,v in enumerate(saved.values()):
            w.writerow([i,*v])
    print(best)
    store_result(conf,trials,best,folder,dict(score=score,seed=conf['seed'],unique=len(saved)))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('case',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--jobs',type=int,default=1)
    a=p.parse_args()
    solve(load(a.case),a.out or a.case.with_suffix(''),a.jobs)
