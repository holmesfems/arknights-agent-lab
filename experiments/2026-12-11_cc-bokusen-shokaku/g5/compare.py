"""Offline sensitivity study. Each process owns its own scheduler copy."""
from collections import Counter
from copy import deepcopy
from statistics import median
from unittest.mock import patch
from archive import *
from observe import CELLS,PASSES
from engine import DATA
import seven_stage

def revised(repeat=0,transition=0):
    # Keep the original enumeration and tie order. Only modify schedule deadlines.
    level=read(FILM.parent/'jp-stage.json')
    alt=deepcopy(level)
    for i,f in enumerate(alt['waves'][0]['fragments']):
        if i: f['preDelay']+=transition
        for a in f['actions']: a['interval']+=repeat
    raw=list(seven_stage.scheduler(level))
    new=list(seven_stage.scheduler(alt))
    changed={(a.t,a.route,a.enemy):round(b.t,7) for a,b in zip(raw,new,strict=True)}
    assert len(changed)==len(raw)==len(DATA['spawns'])
    return [dict(s,t=changed[s['t'],s['route'],s['enemy']]) for s in DATA['spawns']]

OPTIONS={'field':{}, 'stamp22':dict(spawn_interval=.22),'stamp30':dict(spawn_interval=.30),
         'wait':dict(gate_delay=.96),'repeat':dict(repeat=1/3),
         'fragment':dict(transition=2/3),'both':dict(repeat=1/3,transition=1/3),
         'narrow':dict(line_radius=.5)}

def load(name):
    return [json.loads(l) for l in (OUT/(name+'.jsonl')).read_text('utf8').splitlines()]

def select(data,start):
    return [o for o in data if 'body' in o and start+3.8<=o['t']<start+5.3]

def delta(data,start,frames):
    # Uniquely visible fish on the top straight only. No nearest-neighbour assignment.
    xs=[];dx=[];slow=0
    for o in select(data,start):
        t=o['t'];x=o['body'][2]
        xs.append((x-10)/.6+t-start-.3)
        f=frames.get(t)
        if not f: continue
        fish=[e for e in f['enemies'].values() if e['name']=='浪裏玄跳' and not e['hidden']
              and e['pos'][0]>=7 and e['pos'][1]==0]
        if len(fish)==1:
            dx.append(x-fish[0]['pos'][0])
            slow+=int(any(end>t for end in fish[0]['stone']))
    return dict(n=len(xs),free_lag_s=round(median(xs),3) if xs else None,
                paired=len(dx),slow=slow,dx=round(median(dx),3) if dx else None,
                median_abs_dx=round(median(map(abs,dx)),3) if dx else None)

def score(plan,data,key):
    opts=OPTIONS[key].copy()
    schedule=revised(opts.pop('repeat',0),opts.pop('transition',0))
    # Keep diagnostic continuation separate from first invalid action or loss.
    samples={o['t'] for o in data if 'body' in o or 116<o['t']<152}
    with patch.dict(DATA,spawns=schedule):
        m=Model(plan,True,trace=True)
        m.cfg.update(opts)
        r=m.run(175,samples)
        strict=Model(plan)
        strict.cfg.update(opts)
        strict.run(175)
    frames={f['t']:f for f in r['frames']}
    if strict.errors:
        assert strict.errors[0]['t']==m.errors[0]['t']
    fail=[(o['t'],o['reason']) for o in strict.errors]
    leaks=[(e['t'],e['name']) for e in m.leaks]
    hits=Counter()
    # Equal weight per tile per second. Avoid matching within 0.2s of a predicted transition.
    by_sec={}
    for o in data:
        t=o['t']
        if not 116<t<140: continue
        for k,v in o['cells'].items():
            if k in CELLS: by_sec.setdefault((k,int(t)),[]).append((t,v))
    for (k,_),pairs in by_sec.items():
        if len(pairs)<2 or len(set(v for _,v in pairs))!=1: continue
        t,v=pairs[len(pairs)//2]
        # Score the same observed tile-seconds for every branch, including boundary cases.
        glyphs={(x,y):g for x,y,g in frames[t]['stage']['glyphs']}
        hits['match' if glyphs[CELLS[k]]==v else 'miss']+=1
    walls=[o['t'] for o in data if o['cells'].get('wall') and 140<o['t']<152]
    removed=next((e['t'] for e in r['stage_events'] if e['op']=='wall_removed' and tuple(e['pos'])==(6,0)),None)
    return dict(strict_error=fail[:1],strict_leak=strict.leaks[:1],diagnostic_leak=leaks[:1],
                diagnostic_errors=len(m.errors),passes=[delta(data,s,frames) for s in PASSES],
                glyphs=dict(hits),wall_last_seen=max(walls,default=None),wall_removed=removed,
                early_dives=[e['t'] for e in r['stage_events'] if e['op']=='dive' and 110<e['t']<144])

def evaluate(name):
    data=load(name)
    plan,log=archive(name)
    manifest=read(OUT/(name+'.source.json'))
    if manifest['parts']!=log['parts'] or plan['events']!=manifest['events']: raise ValueError('archive changed')
    results={k:score(plan,data,k) for k in OPTIONS}
    save(name+'.scores.json',results)
    return name

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=3) as pool:
        print(list(pool.map(evaluate,sys.argv[1:] or ['G3A14','G3A15','G3A16','G3A18'])))

