"""Rank approaches at the two observed DP phases; diagnostic, not independent win rate."""
from six import *
def trial(job):
    spec,seed,phase=job
    a=chart(*spec)
    a=[dict(e,t=265.2) if e['t']==T['events'][74]['t'] else e for e in a]
    b=setup(a,seed,phase)
    r=b.run(500,pause=294.3)
    if r==b and (3,0) in b.reserved():
        a=sorted([dict(e,t=299) if e['t']==294.3 else e for e in a],key=lambda x:x['t'])
        b=b.fork(dict(b.plan,events=a));r=b
    if r==b:r=b.run(500,pause=311.8)
    if r==b and 'バグパイプ' in b.units:
        a=sorted(a+[dict(t=311.8,op='retreat',name='バグパイプ')],key=lambda x:x['t'])
        b=b.fork(dict(b.plan,events=a));r=b
    if r==b:r=b.run(500)
    return [spec,seed,phase,b.t,b.kills,b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else r['outcome']]
if __name__=='__main__':
    specs=[r[0] for r in json.loads((HERE/'six.json').read_text()) if r[1]>180 and r[0][2]==[6,0]]
    jobs=[(s,seed,445 if seed%2 else 461) for s in specs for seed in range(2300,2312)]
    with ProcessPoolExecutor(6) as pool:
        data=list(pool.map(trial,jobs))
    (HERE/'six_select.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for s in specs:
        z=[r for r in data if r[0]==s]
        print(s,[sum(x[3]>t for x in z) for t in [180,215,260,300]],max(r[4] for r in z))
