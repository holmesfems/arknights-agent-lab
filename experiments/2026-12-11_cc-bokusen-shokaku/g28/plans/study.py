"""Offline evaluation. One isolated engine per worker process."""
from pathlib import Path
import os, sys, random, json, statistics, hashlib, copy
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def read(f):
    return json.loads(Path(f).read_text(encoding='utf-8-sig'))
def save(f,x):
    (HERE/f).write_text(json.dumps(x,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def path(m):
    return ROOT/{'A':'g25_next','Q':'g275','R':'g28'}[m]
def setup(m):
    global engine
    os.environ.pop('G275_MODEL',None)
    sys.path[:0]=[str(path(m)),str(ROOT)]
    if m=='A':
        import battle as engine
    else:
        import shoal as engine
    assert Path(engine.__file__).resolve().parent==path(m)
def jitter(plan,r,bias,seed,guard=0):
    # Follow the third audit's independent time groups and its ordering constraint.
    # Optional visible-CD protocol defers actual actions, never changes simulation checks.
    p=copy.deepcopy(plan)
    rng=random.Random(seed)
    delta={}
    t=0
    stone=-100
    for a in p['events']:
        o=a['t']
        if o not in delta:delta[o]=bias+(rng.uniform(-r,r) if r else 0)
        t=max(t,round(o+delta[o],3))
        if a.get('value')=='Stone':
            if guard:t=max(t,round(stone+guard,3))
            stone=t
        a['t']=t
    return p
configs={
    'nominal':{},'pm0.1':dict(r=.1),'pm0.2':dict(r=.2),'late+0.2':dict(bias=.2),
    'hz5':dict(hz=5),'hz20':dict(hz=20),'hz30':dict(hz=30),
    'pm0.2_CD':dict(r=.2,guard=4.07),'pm0.1_CD':dict(r=.1,guard=4.07),
    'aircap':dict(model={'stone_layers':1,'paired_slow':0,'trap_radius':.5}),
    'product':dict(model={'stone_layers':1,'paired_slow':1}),
    'delay135':dict(model={'stone_delay':1.35}),
    'delay140':dict(model={'stone_delay':1.40}),
    'delay125':dict(model={'stone_delay':1.25}),
}
def trial(job):
    name,plan,label,i=job
    c=configs[label]
    p=jitter(plan,c.get('r',0),c.get('bias',0),9100+i,c.get('guard',0))
    p.update(seed=7100+i,model={**p.get('model',{}),**c.get('model',{})})
    r=engine.simulate(p,210,hz=c.get('hz',10))
    err=(r['errors'] or [{}])[0]
    m=r.get('metrics') or {}
    cause=m.get('cause') or {}
    return dict(plan=name,cond=label,i=i,valid=r['valid'],outcome=r['outcome'],err=err.get('reason'),
                err_t=err.get('t'), action=err.get('action'),leak=cause.get('t'),enemy=cause.get('name'),
                id=cause.get('id'),kills=m.get('kills'),defense=m.get('defense'),minDP=m.get('min_dp'))
def summarize(rows):
    valid=[r for r in rows if r['valid']]
    def median(col):
        vals=[r[col] for r in valid if r[col]!=None]
        return statistics.median(vals) if vals else None
    return dict(n=len(rows),valid=len(valid),wins=sum(x['outcome']=='VICTORY' for x in valid),
        defense=median('defense'),kills=median('kills'),
        errors=dict(Counter(r['err'] or 'incomplete' for r in rows if not r['valid'])))
def bench(m,name):
    f=ROOT/'g275/search/bridge_wide.json' if name=='wide' else HERE/(name+'.json')
    plan=read(f)
    keys=(*path(m).glob('*.py'),*path(m).glob('battle*.json'))
    hashes={k.name:digest(k) for k in keys if k.stem in ['battle','battle_stage','battle_ops','shoal','detectors','inscription','prts_model']}
    active=[k for k in configs if not (k=='aircap' and m!='R')]
    jobs=[(name,plan,label,i) for label in active
          for i in range(64 if label.startswith('pm') or label=='nominal' else 16)]
    with ProcessPoolExecutor(9,initializer=setup,initargs=(m,)) as pool:
        rows=list(pool.map(trial,jobs,chunksize=4))
    groups={label:summarize([r for r in rows if r['cond']==label]) for label in active}
    assert all(digest(path(m)/k)==v for k,v in hashes.items()),'Engine changed during benchmark. Repeat.'
    save(f'{m}_{name}.json',dict(model=m,hashes=hashes,plan_hash=digest(f),summary=groups,rows=rows))
    print(m,name,groups,flush=True)
if __name__=='__main__':
    for m in sys.argv[1].split(','):
        for name in sys.argv[2:]:bench(m,name)

