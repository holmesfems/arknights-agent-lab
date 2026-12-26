"""Test opening order and when to spend the first manual burst. Keep other units fixed."""
from pivot import retime, actions, load, write, HERE, scenarios
from itertools import groupby
import argparse


def scan(parent,dest):
    data=load(HERE/parent/'report.json')
    sid=next(iter(data))
    prior=data[sid]
    conf=load(HERE/(prior['origin']+'.json'))
    trials=scenarios(conf,sid)
    b=trials[0]
    original=prior['steps']
    unit=next(k for t,k,p,d in original if 'wide' in b.units[k].get('skill',{}))
    rows=[]
    candidates=[]
    for swap in (False,True):
        seq=original[:]
        if swap:
            seq[:2]=seq[1::-1]
        seq=retime(b,[(0 if i<2 else t,k,p,d) for i,(t,k,p,d) in enumerate(seq)])
        delay=next(t for t,k,p,d in seq if k==unit)+b.units[unit]['skill']['delay']
        window=[]
        for hold in range(int(delay),int(delay)+26):
            for m in trials:
                m.conf['wait_skill']={unit:hold}
            res=[m.run(seq,True) for m in trials]
            lost=[o['loss'] for o in res]
            n_dead=sum(len(o['deaths']) for o in res)
            score=(sum(o['reason']!='resolved' for o in res),max(lost),sum(lost),n_dead)
            rows.append(dict(swap=swap,hold=hold,loss=lost,deaths=n_dead))
            window.append((score,hold,res))
        for score,batch in groupby(window,key=lambda x:x[0]):
            batch=list(batch)
            _,hold,res=batch[(len(batch)-1)//2]
            candidates.append(((*score,-len(batch),hold),seq,res))
    score,steps,res=min(candidates,key=lambda x:x[0])
    dest.mkdir(exist_ok=True,parents=True)
    events=res[0]['events']
    for x in res:
        x.pop('events')
    conf.update(wait_skill={unit:score[-1]},battle=dest.name)
    write(dest/'input.json',conf)
    write(dest/(sid+'.chart.json'),actions(b,steps,dest.name,events))
    write(dest/(sid+'.events.json'),events)
    write(dest/'report.json',{sid:dict(origin=parent,steps=steps,score=score,results=res,scan=rows)})
    print(score,steps,[x for x in events if x[1] in ('skill','ground','ver','leak','death','absorb')])
    print([o['sec'] for o in res])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('origin')
    p.add_argument('target')
    a=p.parse_args()
    scan(a.origin,HERE/a.target)
