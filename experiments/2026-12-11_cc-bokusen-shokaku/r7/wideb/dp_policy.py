"""Pair omission, delayed bait and delayed bait with a visible retreat on fresh RNG."""
from dp_validate import *
def policy(seed,events=None,prefix=''):
    a=events if events is not None else [dict(e,t=265.2) if i==74 else e for i,e in enumerate(T['events'])]
    b=WaitStone(start(dict(T,events=a),seed,'launch').plan);b.interval_f=9
    def finish(c,r,tag):
        if r==c:r=c.run(500)
        if c.kills==57:
            p=dict(c.plan,events=c.accepted)
            d=Model(p);r=d.run(500)
            assert d.t==c.t and d.life==1 and r['outcome']=='VICTORY'
            (HERE/f'{prefix}{tag}_{seed}.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),'utf8')
        return c.t,c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']
    r=b.run(500,pause=294.3)
    held=r==b and (3,0) in b.reserved()
    if held:
        c=b.fork(dict(b.plan,events=a[:80]+a[81:]))
        prior=finish(c,c,'prior')
        b=b.fork(dict(b.plan,events=sorted([dict(e,t=299) if i==80 else e for i,e in enumerate(a)],key=lambda e:e['t'])))
        r=b
    if r==b:r=b.run(500,pause=311.8)
    live=r==b and 'バグパイプ' in b.units
    if live:
        q=sorted(b.plan['events']+[dict(t=311.8,op='retreat',name='バグパイプ')],key=lambda e:e['t'])
        d=b.fork(dict(b.plan,events=q))
        final=finish(d,d,'policy')
    late=finish(b,r,'unchanged' if live else 'policy')
    return seed,held,live,prior if held else late,late,final if live else late
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(policy,range(1760,1952)))
    (HERE/'dp_policy.json').write_text(json.dumps(rows),'utf8')
    print(sum(x[1] for x in rows),sum(x[2] for x in rows))
    for i in (3,4,5):
        print(Counter(x[i][-1] for x in rows),[x[0] for x in rows if x[i][-1]=='VICTORY'])
