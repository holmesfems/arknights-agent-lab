"""No gauge replacement. Local coin hypothesis at 147-155.65 and early bait."""
from coin_window import trial, TIMES
from ridge_turn import branch
from six import chart, start, T, HERE, WaitStone, ProcessPoolExecutor, Counter, json

def run_until_ines(a,seed,adaptive,k=78):
    b=start(dict(T,events=a),seed,'launch')
    if adaptive:
        b=WaitStone(b.plan)
        b.interval_f=9
    assert b.rec.phase==0 and b.run(500,pause=139)==b
    b=branch(b,21,False)
    assert b.run(500,pause=147)==b
    assert (a[41]['t'],a[42]['t'])==TIMES[k]
    return trial(b,*TIMES[k],3.97,.6,0,.18,{78:1,79:1.13}[k],resume=True)

def run(seed,k=78):
    a=chart(104,(6,2),(5,0),145,150.65,stone_t=108.5)
    times={30:108.51,33:114,42:TIMES[k][1],48:175.5,50:181,74:265.2}
    a=sorted([dict(e,t=times.get(i,e['t'])) for i,e in enumerate(a)],key=lambda x:x['t'])
    c=run_until_ines(a,seed,True,k)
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
    if c.kills==57 and not c.errors and not c.leaks:
        check=run_until_ines(c.accepted,seed,False,k)
        r=check.run(500)
        assert r['outcome']=='VICTORY' and c.t==check.t and check.life==1 and check.done==len(c.accepted)
        (HERE/(f'coin_win_{seed}.json' if k==78 else f'coin{k}_win_{seed}.json')).write_text(json.dumps(dict(seed=seed,events=c.accepted,k=k),ensure_ascii=False,indent=2),'utf8')
    return [seed,round(c.t,3),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']]

if __name__=='__main__':
    import sys
    from functools import partial
    k=int(sys.argv[1]) if len(sys.argv)>1 else 78
    seeds=[2712,*range(2800,2864)] if k==78 else [2712,*range(2900,3028)]
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(partial(run,k=k),seeds))
    print(data[0],Counter(x[3] for x in data[1:]),sorted(data[1:],key=lambda r:-r[1])[:5])
    name='coin_policy.json' if k==78 else f'coin{k}_policy.json'
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False),'utf8')
