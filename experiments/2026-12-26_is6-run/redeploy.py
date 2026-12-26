"""Counterfactuals for a fixed prefix. Search release time, return time, tile and facing.

No screen input. Time and placement candidates use the same live prefix in all branches.
"""
from collections import Counter
from math import dist
from random import Random
from pathlib import Path
import csv
import argparse
from pivot import actions
from plan import HERE, scenarios, load, write, HZ
from reuse import TEX, Rotation, retreat


def read_job(job):
    sid=job['sid']
    conf={**load(HERE/(job['source']+'.json')),**job['options']}
    if job['perTime'] < 1 or not job['retreatTimes'] or not job['deploymentTimes']:
        raise ValueError('supply a positive location budget and both time lists')
    if 'rotation' not in conf:
        raise ValueError('requires S3 rotation settings')
    conf['samples']=[job['start'],*job['deploymentTimes']]
    prefix=job.get('steps')
    if prefix is None:
        prefix=load(HERE/job['parent']/'report.json')[sid]['steps']
    if 'observedTimes' in job:
        for v,t in zip(prefix,job['observedTimes'],strict=True):
            v[0]=t
    if any(step[0]>job['start'] for step in prefix):
        raise ValueError('unobserved action in prefix')
    if any(b[0]<a[0] for a,b in zip(prefix,prefix[1:])):
        raise ValueError('prefix must be chronological')
    return scenarios(conf,sid),prefix


def evaluate(cases,plan,details=False):
    results=[m.run(plan,details) for m in cases]
    # Discard attempted rotations not reached before combat ended.
    invalid=sum(o['reason']!='resolved' or o['used']!=len(plan) or o['pending']>0 or o['alive']>0
                for o in results)
    loss=[o['loss'] for o in results]
    dead=[len(o['deaths']) for o in results]
    low=min((hp/m.units[name]['hp'] for m,o in zip(cases,results)
             for name,hp in o['min_hp'].items() if name in m.units),default=0)
    score=(invalid,max(loss),sum(loss),sum(dead),-int(10*max(0,min(.6,low))),
           len(plan),round(sum(o['sec'] for o in results),2))
    return score,results


def targets(cases,base,when,rng,n):
    hits=Counter()
    trial=cases[0]
    venues=trial.options[TEX]
    for m,s in zip(cases,base):
        # Observations can have finer precision than the 5 Hz model clock.
        row=next((e for e in s['events'] if e[1]=='sample' and round(e[0]*HZ)==round(when*HZ)),None)
        if row:
            for p,face in venues:
                hits[p,face]+=sum(min(3,h/4000)*(1+.5*(tuple(xy) in m.areas[TEX,p,face]))
                                   for _,xy,h in row[2] if dist(p,xy)<=1.55)
    # Avoid spending the whole budget on the four facings of one tile.
    ranked=[]
    for (p,face),score in hits.most_common():
        if score>0 and all(q!=p for q,_ in ranked):
            ranked.append((p,face))
    if not ranked:
        return []
    return ranked[:n]+[rng.choice(venues)]


def compare(job,out):
    out.mkdir(exist_ok=True,parents=True)
    cases,prefix=read_job(job)
    rng=Random(job['seed'])
    # Keep projected placements of other operators identical on either branch.
    common=job.get('common',[])
    if any(v[0]<job['start'] or v[1]==TEX for v in common):
        raise ValueError('common suffix must be future actions by other operators')
    def combine(*extra):
        return prefix+sorted([*common,*extra],key=lambda v:v[0])
    s0,initial=evaluate(cases,combine(),True)
    nominal=Rotation(cases[0].units[TEX],cases[0].conf['rotation'])
    cooldown=max(Rotation(c.units[TEX],c.conf['rotation']).cooldown/HZ for c in cases)
    def save(label,plan):
        score,results=evaluate(cases,plan,True)
        write(out/(label+'.chart.json'),actions(cases[0],plan,label,results[0]['events']))
        for r in results:
            r['events']=[a for a in r['events'] if a[1] in
             ('sample','deploy','spend','s3','reset','chariot','skill','retreat','kill','death','leak','available','awaken')]
        write(out/(label+'.json'),dict(score=score,steps=plan,results=results))
    save('stay',combine())
    rows=[]
    with (out/'scan.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f)
        w.writerow(['exit','return','x','y','facing','invalid','worst_loss','sum_loss','deaths',
                    'neg_health_decile','actions','total_seconds'])
        w.writerow(['stay','','','','',*s0])
        for at in job['deploymentTimes']:
            dest=targets(cases,initial,at,rng,job['perTime'])
            if not dest and job.get('explore_empty'):
                venues=cases[0].options[TEX]
                dest=rng.sample(venues,min(job['perTime'],len(venues)))
            for leave in job['retreatTimes']:
                if leave<job['start'] or at-leave+1e-9<nominal.cooldown/HZ:
                    continue
                for p,d in dest:
                    plan=combine(retreat(leave),[at,TEX,p,d])
                    score,res=evaluate(cases,plan)
                    w.writerow([leave,at,*p,d,*score])
                    rows.append((score,plan))
    viable=[p for p in rows if not p[0][0]]
    best=min(viable,key=lambda x:x[0],default=None)
    if best:
        save('reuse',best[1])
    result=dict(run=job['battle'],sid=job['sid'],start=job['start'],seed=job['seed'],
                stay=s0,rotation_count=len(rows),valid_all=len(viable),max_cooldown=cooldown,
                 best=best[0] if best else None,suffix=[v for v in best[1][len(prefix):] if v[1]==TEX] if best else [],
                selected='reuse' if best and best[0]<s0 else 'stay')
    write(out/'comparison.json',result)
    print(result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('job',type=Path)
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    compare(load(args.job),args.out or args.job.with_suffix(''))
