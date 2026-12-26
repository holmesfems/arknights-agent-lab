"""Search from an observed empty interval. Only score still unspawned enemies."""
from argparse import ArgumentParser
from pathlib import Path
from collections import Counter
import csv
from math import dist
from random import Random
from time import perf_counter
from plan import scenarios, load, write, HZ
from predict import TEX, RAI, KAL, HOS, EY
from reuse import retreat
from pivot import actions


def options(b, rng, times):
    resume=b.conf['resume']
    busy={tuple(p) for _,_,p,_ in resume['field']}
    tower=next(k for k,c in b.units.items() if c.get('summon') and
               k not in [n for _,n,*_ in resume['field']])
    flow=Counter()
    paths=[]
    for t,k,i in b.m.waves[resume['wave']][0]:
        tm=t/HZ+resume['wave_start']
        if tm<resume['now']:
            continue
        track=b.tracks[k,i]
        paths.append((tm,track))
        for p in track[::HZ]:
            if not p[2]:
                flow[p[:2]]+=b.es[k].hp/10000
    cover=sorted([(sum(flow[p] for p in b.areas[tower,q,d]),q,d)
                  for q,d in b.options[tower] if q not in busy],reverse=True)
    bases=[[]]+[[[resume['now']+.2,tower,list(p),d]] for _,p,d in cover[:9]]
    yield from bases
    for at in times:
        mobs=[v[round((at-tm)*HZ)] for tm,v in paths if 0<=round((at-tm)*HZ)<len(v)]
        slots=[(sum(dist(p,v[4:])<=1.55 and not v[2] for v in mobs),
                sum(flow[q] for q in b.areas[TEX,p,d]),p,d)
               for p,d in b.options[TEX] if p not in busy]
        unique=[]
        for n,_,p,d in sorted(slots,reverse=True):
            if n and not any(p==pp for pp,_ in unique):
                unique.append((p,d))
        for p,d in unique[:3]:
            for base in ([],bases[1],rng.choice(bases[2:])):
                yield base+[[at,TEX,list(p),d]]


def score(cases,plan):
    metrics=[]
    for m in cases:
        r=m.run(plan,True)
        events=r['events']
        crossing=[e for e in events if e[1]=='sample' and e[0]>=m.conf['resume']['now']]
        # Secondary diagnostic: peak HP of non-hidden enemies on the defense side.
        x=m.m.goals[0][0] if isinstance(m.m.goals,list) else min(m.m.goals)[0]
        pressure=max([sum(hp for _,(cx,_),hp in row[2] if cx<=x) for row in crossing] or [0])
        metrics.append([int(r['reason']!='resolved' or r['used']!=len(plan)),r['loss'],
                        sum(e[1]=='swallowed' for e in events),len(r['deaths']),pressure,r['sec']])
    rank=(sum(q[0] for q in metrics),max(q[1] for q in metrics),sum(q[1] for q in metrics),
          sum(q[2] for q in metrics),sum(q[3] for q in metrics),
          max(q[4] for q in metrics),len(plan),max(q[5] for q in metrics))
    return rank,metrics


def main(conf,out):
    cases=scenarios(conf,conf['candidates'][0])
    rng=Random(conf['seed'])
    out.mkdir(exist_ok=True,parents=True)
    start=perf_counter()
    trials={}
    def evaluate(seq):
        if str(seq) not in trials:
            trials[str(seq)]=(*score(cases,seq),seq)
    for seq in options(cases[0],rng,conf['times']):
        evaluate(seq)
    leading=sorted([p for p in trials.values() if p[2] and p[2][-1][1]==TEX],key=lambda x:x[0])
    for rank,stats,seq in leading[:10]:
        for target in leading:
            t=seq[-1][0]+8.4
            dest=target[-1][-1]
            if dest[0]>=t+16 and rng.random()<.17:
                evaluate(seq+[retreat(t),dest])
                if len(trials)>=conf['budget']:
                    break
        if len(trials)>=conf['budget']:
            break
    results=sorted(trials.values(),key=lambda x:x[0])
    with (out/'scan.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f)
        w.writerow(['invalid','worst_loss','sum_loss','swallowed','deaths','peak_hp','actions','max_sec','branch_stats','plan'])
        for score0,stats,seq in results:
            w.writerow([*score0,stats,seq])
    for label,(_,metrics,seq) in [('best',results[0]),('hold',trials['[]'])]:
        r=cases[0].run(seq,True)
        write(out/(label+'.chart.json'),actions(cases[0],seq,label,r['events']))
        write(out/(label+'.json'),dict(steps=seq,branches=metrics,**r))
        print(label,seq,metrics)
        print([v for v in r['events'] if v[1] in ('skill','s3','swallowed','retreat')])
    print('unique',len(results),'seconds',round(perf_counter()-start,2))


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('job',type=Path)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    main(load(args.job),args.out or args.job.with_suffix(''))
