"""At 176s identify the otherwise losing diagonal pattern and change course."""
from diagonal import diagonal
from hp_policy import branch,observe,choose,Model,start,HERE,json,ProcessPoolExecutor,Counter
D=diagonal(177.95,1.25,201.5,.4,250,267,(5,0))

def replay(seed):
    b=start(seed,176)
    cue=observe(b)['fish']
    if cue=='010':
        label,p='early',D
    else:
        assert b.run(500,pause=181)==b
        label,p=choose(observe(b))
        if label=='horizontal':p=branch(b,'fast')
    c=b.fork(dict(p,seed=seed))
    if c.run(500,pause=308)==c:
        if not observe(c)['bag']:
            a=[dict(e,t=308.3) if 308<=e['t']<=312 else e for e in p['events']]
            c=c.fork(dict(c.plan,events=a))
        c.run(500)
    fixed=dict(c.plan,events=c.accepted+[e['action'] for e in c.errors[:1]])
    d=Model(fixed)
    r=d.run(500)
    assert (d.t,d.kills,d.life,d.leaks,d.errors)==(c.t,c.kills,c.life,c.leaks,c.errors)
    if r['outcome']=='VICTORY':
        (HERE/f'two_routes_{seed}.json').write_text(json.dumps(fixed,ensure_ascii=False,indent=2),'utf8')
    return dict(seed=seed,cue=cue,route=label,end=c.t,kills=c.kills,outcome=r['outcome'],
                cause=c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else None)

if __name__=='__main__':
    check=replay(474)
    print(check,flush=True)
    assert check['route']=='early' and check['outcome']=='VICTORY'
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(replay,range(1088,1184)))
    (HERE/'two_routes.json').write_text(json.dumps(rows,indent=2),'utf8')
    for route in set(x['route'] for x in rows):
        a=[r for r in rows if r['route']==route]
        print(route,len(a),[sum(x['end']>=t for x in a) for t in (220,260,280,300,320)],Counter(x['cause'] for x in a),[x['seed'] for x in a if x['outcome']=='VICTORY'])
