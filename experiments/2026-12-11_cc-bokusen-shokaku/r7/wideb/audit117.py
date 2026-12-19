"""Replay the entire chart without search forks. Conditions are explicit, not defaults."""
from finish117 import *
P=json.loads((HERE/'candidate117.json').read_text('utf8'))
def replay(seed,plan=P,skip=(),watch=False):
    b=WaitStone(dict(plan,seed=seed));b.interval_f=9;b.shape='tile'
    if watch:b.watch_stones()
    if b.run(500,pause=104.811)!=b:return b
    if 'dp' not in skip:b.dp=16;b.rec.phase=461
    if b.run(500,pause=139)!=b:return b
    if 'wind' not in skip:b=branch(b,21,False)
    if b.run(500,pause=147)!=b:return b
    if 'coin' not in skip:
        b=trial(b,150.65,152.4,3.97,.6,0,.18,0 if 'visibility' in skip else 1.07,resume=True,return_failure=True)
        if not b or b.errors or b.leaks:return b
    if b.run(500,pause=161)!=b:return b
    if 'path' not in skip:
        for e in b.enemies.values():diagonal(e)
    if 'shadow' not in skip:b.shadow=b.shadow-b.units['イネス']['area']
    if 'late' not in skip:b.cfg=dict(b.cfg,coin_radius=3.97,coin_projectile=.18)
    return b
def report(b):
    if not b:return [0,0,'coin missing']
    if b.errors or b.leaks:res={}
    else:res=b.run(500)
    status=b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else res['outcome']
    same=b.accepted==b.plan['events']
    if status=='VICTORY':assert b.kills==57 and b.life==1 and not b.errors and not b.leaks
    return [b.t,b.kills,status,same,b.life]
def batch(seed):
    return [seed]+report(replay(seed))
if __name__=='__main__':
    for k in ('none','dp','wind','coin','visibility','path','shadow','late'):
        print(k,report(replay(3185,skip=(k,))),flush=True)
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(batch,range(3300,3396)))
    (HERE/'audit117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(r[3] for r in data),[sum(x[1]>t for x in data) for t in (160,180,210,230,260,290,320)], [x for x in data if x[3]=='VICTORY'])
