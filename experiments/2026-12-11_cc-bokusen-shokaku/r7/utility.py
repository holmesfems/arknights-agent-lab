"""Read-only utility audit on a fixed JP panel; no control or device imports."""
from model import Model,OUT,r6,sys
from run50_block import Trial,squad,ProcessPoolExecutor
from run50 import SEEDS
from itertools import product
from collections import Counter
from statistics import mean
from contextlib import redirect_stdout
from io import StringIO
import json
sys.path.insert(0,str(OUT.parent/'g5'))
from archive import archive,FILM
S=(17,18,21,25,26,27)
A=(53,54,55,56)

def read_rows(name):
    return [json.loads(l) for l in (FILM/name/'index.jsonl').read_text('utf8').splitlines()]

def thirteen(k):
    # Run 50 actions 0..63 have the same semantics, including the stop toggles.
    plan=squad.inputs()
    ref=[r for r in read_rows('G3S27') if r['op'] not in ('run','until')]
    byid=dict(zip([r['id'] for r in ref[:64]],plan['events'][:64],strict=True))
    for ix,j in [(64,70),(65,64),(66,67),(67,68),(68,62)]:
        byid[ref[ix]['id']]=plan['events'][j]
    rows=read_rows('G3S'+str(k))
    if k==17:
        rows+= [dict(r,game_t=round(rows[-1]['game_t']+r['game_t'],5)) for r in read_rows('G3S17b')]
    events=[]
    obs=[]
    for row in rows:
        t=row['game_t']
        if row['op'] not in ('run','until') and not row.get('error'):
            events.append(dict(byid[row['id']],t=t))
        obs.append(dict(t=t,id=row['id'],dp=row.get('cost'),slots=row.get('deploy_left'),
                        kills=(row.get('enemies') or [None])[0],life=row.get('life')))
    assert all(x['t']<=y['t'] for x,y in zip(events,events[1:]))
    assert len(events)=={17:69,18:52,21:42,25:42,26:68,27:69}[k]
    return dict(plan,events=events),obs

def seven(k):
    with redirect_stdout(StringIO()):
        p,l=archive('G3A'+str(k))
    return p,l['stream']

def check(task):
    k,mode,seed=task
    p,obs=(thirteen if k in S else seven)(k)
    p=dict(p,seed=seed)
    if k in S:
        if mode=='floor_route':
            p=dict(p,model=dict(p.get('model',{}),project_route=True))
        b=Trial(p)
        b.mode='floor' if mode=='floor_route' else mode
        b.fish_cost=2
    else:
        b=Model(p)
    end=330 if k in (17,27) else obs[-1]['t']
    last={o['t']:o for o in obs}
    r=b.run(end,samples=sorted(last) if seed==0 else ())
    row=dict(trial=('S' if k in S else 'A')+str(k),mode=mode,seed=seed,actions=len(p['events']),
             done=b.done,outcome=r['outcome'],end=end,stop=b.t,kills=b.kills,life=b.life,
             leak=b.leaks[:1],errors=b.errors[:1])
    if seed==0:
        frames={f['t']:f for f in b.frames}
        row['samples']=[]
        for t,o in last.items():
            if o.get('life')!=1 or t>=b.t and (b.errors or b.leaks):continue
            if t not in frames:continue
            f=frames[t]
            entry=dict(t=t,id=o['id'],as_of=f['as_of'])
            for key in ('dp','kills','slots'):
                if o.get(key) is not None:
                    entry[key]=[o[key],f[key]]
            row['samples'].append(entry)
        if b.errors:
            u=b.units.get(b.errors[0]['action'].get('name'))
            if u:row['sp']=[u['sp'],u['p']['need']]
    return row

if __name__=='__main__':
    tasks=list(product(S,('deployment','floor','floor_route'),(50002,*SEEDS)))+list(product(A,('deployment',),(50002,*SEEDS)))
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(check,tasks))
    r6.save(OUT/'utility.json',rows,True)
    for r in rows:
        if r['seed']==0:
            print(r['trial'],r['mode'],r['stop'],r['done'],r['outcome'],r['errors'][:1],r.get('sp'))
