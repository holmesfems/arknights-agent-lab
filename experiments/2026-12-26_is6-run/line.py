"""Recover after observed contact. Evaluate a prefix, not victory at the horizon."""
from pathlib import Path
import argparse
from fortify import scenarios, load, write, HERE, HOS, KAL, PT, RAI, EY, actions, Interception


def probe(out):
    conf=load(HERE/'b09r.json')
    conf['seconds']=220
    prefix=load(HERE/'b09check/report.json')['steps'][:3]
    for card,t in zip(prefix,[19.2,35.2,55.2]):
        card[0]=t
    cases=scenarios(conf,conf['candidates'][0])
    b=cases[0]
    line=Interception(cases,conf['seed'])
    rows=[]
    # Cover the shared approach with a ground unit and keep a healer in range.
    for p in line.choke:
        options=[(q,f) for q,f in b.options[HOS] if q==p]
        # Match the attack direction to the last non-hidden segment.
        route=next(tr for (k,i),tr in b.tracks.items() if k==b.ritual.key)
        before=[v[:2] for v in route[max(i for i,v in enumerate(route) if v[2])+1:]]
        prev=before[before.index(p)-1]
        face=next(f for q,f in options if prev in b.areas[HOS,q,f])
        for k in (PT,KAL,RAI):
            for q,f in b.options[k]:
                reg=b.areas[k,q,f]
                if (p not in reg or q==tuple(prefix[0][2]) or line.exposed[q] and k==RAI):
                    continue
                for after in (0,156):
                    seq=prefix+[[132,HOS,p,face],[133,k,q,f]]
                    b.conf['cast_after']={EY:[84.6,180],HOS:[after],KAL:[after]}
                    r=b.run(seq)
                    score=(r['loss'],len(r['deaths']),int(k!=PT),line.exposed[q],
                           -min(r['min_hp'].get(HOS,0),r['min_hp'].get(k,0)))
                    rows.append(dict(score=score,steps=seq,cast_after=b.conf['cast_after']))
    rows.sort(key=lambda r:r['score'])
    best=rows[0]
    b.conf['cast_after']=best['cast_after']
    b.conf['seconds']=260
    r=b.run(best['steps'],True)
    out.mkdir(parents=True,exist_ok=True)
    write(out/'grid.json',rows)
    write(out/'probe.json',dict(**best,seconds=260,**r))
    write(out/'probe.chart.json',actions(b,best['steps'],'b09r',r['events']))
    print(len(rows),best,r['reason'],r['loss'],r['deaths'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=HERE/'b09r')
    probe(p.parse_args().out)
