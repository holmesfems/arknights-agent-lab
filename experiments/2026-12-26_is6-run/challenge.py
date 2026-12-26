"""One-factor and joint sensitivities of saved intercepts, with matched inputs."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import dist
from pathlib import Path
import csv
from fortify import scenarios, store_result, load, write, HERE, EY, HOS, ZIMA, PT, RAI, KAL, GUM, TEX, VER, ASC


def init(job):
    global trials
    conf=load(HERE/(job['parent']+'.json'))
    conf['scenarios']=job['cases']
    trials=scenarios(conf,conf['candidates'][0])


def variants(job):
    original=load(HERE/job['parent']/'report.json')['steps']
    b=trials[0]
    yield 'full',original
    low=[a for a in original if a[1]!=ASC]
    yield 'no_ambusher',low
    yield 'same_tile_texas',[[at,TEX if k==ASC else k,p,d] for at,k,p,d in original]
    source=next(q for t,n,q,d in original if n==ZIMA)
    # Aim the adjacent blocker at the front, and direct arts attacks at the shared approach.
    def turn(plan,units):
        rotated=[]
        for t,n,p,d in plan:
            if n in units:
                choices=[(tuple(source) in b.areas[n,q,f],f) for q,f in b.options[n] if q==tuple(p)]
                if max(choices)[0]:
                    d=max(choices)[1]
            rotated.append([t,n,p,d])
        return rotated
    for label,units in [('guard',[HOS]),('focus',[HOS,RAI]),('arts',[RAI])]:
        plan=turn(original,units)
        yield label,plan
        yield label+'_early',[[at if n not in (KAL,GUM) else at-22,n,p,d] for at,n,p,d in plan]
    for i,(_,steps) in enumerate(load(HERE/job['parent']/'frontier.json')[1:]):
        yield 'shortlist'+str(i+1),steps


def evaluate(inp):
    name,plan=inp
    rows=[]
    for c in trials:
        r=c.run(plan)
        first=r['leaks'][0] if r['leaks'] else None
        rows.append([name,c.conf['name'],r['reason'],r['loss'],len(r['deaths']),r['sec'],
                     *(r['boss']['times']+[None,None,None])[1:3],
                     first[0] if first else None,first[2] if first else None])
    return rows


def run(job,out,jobs):
    init(job)
    out.mkdir(exist_ok=True,parents=True)
    profiles=dict(variants(job))
    write(out/'options.json',profiles)
    table={}
    with ProcessPoolExecutor(jobs,initializer=init,initargs=(job,)) as pool:
        with (out/'grid.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f)
            w.writerow(['option','case','result','loss','deaths','finish','phase1','phase2','first_leak','who'])
            for rows in pool.map(evaluate,profiles.items()):
                name=rows[0][0]
                w.writerows(rows)
                regular=[r for r in rows if r[1]!='unblockable']
                table[name]=[sum(r[2]!='resolved' for r in regular),sum(r[3] for r in regular),
                             sum(r[4] for r in regular),sum(r[5] for r in regular)//10]
                print(name,table[name],[r[3] for r in rows],flush=True)
    winner=min(table,key=table.get)
    print(winner,profiles[winner])
    write(out/'scores.json',table)
    store_result(dict(battle=job['battle']),trials[:3],profiles[winner],out,dict(selected=winner))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('job',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--jobs',type=int,default=1)
    a=p.parse_args()
    run(load(a.job),a.out or a.job.with_suffix(''),a.jobs)
