"""Choose a suffix from visible cues, replay accepted events from zero, pair by seed."""
from observe import observe
from wait_stone import WaitStone, Model, ProcessPoolExecutor, HERE, json, Counter
from timing_panel import P, chart


def choose(obs):
    if obs['fish']=='101':
        return 'diagonal',dict(P,events=[dict(e,pos=[6,2]) if e['t']==218.25 else e for e in P['events']])
    if obs['fish']=='110':
        return 'horizontal',chart((178,185,189.2,202.5))
    return 'other',P

def trial(seed, delay=315, paired=True):
    b=WaitStone(dict(P,seed=seed))
    b.interval_f=9
    assert b.run(500,pause=181)==b
    obs=observe(b)
    label,p=choose(obs)
    pair=dict(seed=seed,observation=obs,route=label)
    for name,plan in ([('fixed',P),('policy',p)] if paired else [('policy',p)]):
        c=b.fork(dict(plan,seed=seed))
        changed=False
        if c.run(500,pause=308)==c:
            if name=='policy' and observe(c)['bag']:
                changed=True
                c=c.fork(dict(c.plan,events=[dict(e,t=delay) if e['t']==308.3 else e for e in plan['events']]))
            c.run(500)
        actions=c.accepted+[e['action'] for e in c.errors[:1]]
        fixed=dict(c.plan,events=actions)
        replay=Model(fixed)
        r=replay.run(500)
        assert (replay.t,replay.kills,replay.life,replay.errors,replay.leaks)==(c.t,c.kills,c.life,c.errors,c.leaks)
        pair[name]=dict(end=c.t,kills=c.kills,outcome=r['outcome'],late=changed,
                        cause=c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else None)
        if r['outcome']=='VICTORY':
            (HERE/f'adaptive_{name}_{seed}.json').write_text(json.dumps(fixed,ensure_ascii=False,indent=2),'utf8')
    return pair

if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        data=list(pool.map(trial,range(704,800)))
    (HERE/'adaptive.json').write_text(json.dumps(data,indent=2),'utf8')
    print(Counter(r['route'] for r in data))
    for name in ('fixed','policy'):
        print(name,Counter(r[name]['outcome'] for r in data),Counter(r[name]['cause'] for r in data),
              [sum(r[name]['end']>=t for r in data) for t in [220,240,250,260,280,300]],max(r[name]['end'] for r in data))
