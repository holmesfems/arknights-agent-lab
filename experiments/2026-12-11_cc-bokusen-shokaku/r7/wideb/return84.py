"""A84. Condition on the pre-knife gauge, preserve the order and timings of the bird stones."""
from coin_policy import *
from six import setup

def plan():
    a=chart(104,(6,2),(5,0),137,150.65,stone_t=108.5)
    ts={42:152.5,43:152.6,44:152.95,45:152.61,46:152.62,47:160.1,48:175.5,50:181,74:265.2}
    return sorted([dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a)],key=lambda e:e['t'])

def replay(a,seed,adaptive):
    b=setup(a,seed)
    if not adaptive:
        b=start(dict(T,events=a),seed,'launch')
        assert b.run(500,pause=104.811)==b
        b.rec.phase=461
    assert b.run(500,pause=139)==b
    b=branch(b,21,False)
    assert b.run(500,pause=147)==b
    c=trial(b,*TIMES[79],3.97,.6,0,.18,1.13,resume=True)
    assert c.checks[-1]['auto']==(4,0)
    return c

def run(seed):
    a=plan()
    c=replay(a,seed,True)
    r=c.run(500,pause=294.3)
    if r==c and (3,0) in c.reserved():
        q=sorted([dict(e,t=299) if i==80 else e for i,e in enumerate(a)],key=lambda e:e['t'])
        c=c.fork(dict(c.plan,events=q))
        r=c
    if r==c:r=c.run(500,pause=311.8)
    if r==c and 'バグパイプ' in c.units:
        q=sorted(c.plan['events']+[dict(t=311.8,op='retreat',name='バグパイプ')],key=lambda e:e['t'])
        c=c.fork(dict(c.plan,events=q))
        r=c
    if r==c:r=c.run(500)
    if r['outcome']=='VICTORY':
        test=replay(c.accepted,seed,False)
        assert test.run(500)['outcome']=='VICTORY' and test.kills==57 and test.life==1 and test.done==len(c.accepted)
        (HERE/f'return84_win_{seed}.json').write_text(json.dumps(dict(seed=seed,events=c.accepted),ensure_ascii=False,indent=2),'utf8')
    return [seed,c.t,c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']]

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=list(pool.map(run,range(3100,3196)))
    (HERE/'return84.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(x[3] for x in data),sorted(data,key=lambda r:-r[1])[:5])
