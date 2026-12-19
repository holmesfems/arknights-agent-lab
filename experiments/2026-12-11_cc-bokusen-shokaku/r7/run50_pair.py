"""Run 50 two-coin-volley diagnostic. Only analysis uses IDs; simulation uses CoinTrial."""
from run50_coin import CASES,CoinTrial,SEEDS,DEST,ProcessPoolExecutor,r6,squad
from collections import Counter

def start(seed,case='hold'):
    wait,wind,hold,interval,flight,mode=CASES[case]
    b=CoinTrial(dict(squad.inputs(),seed=seed))
    b.wait=None if wait==3 else wait
    b.hold,b.mode,b.fish_cost=hold,mode,2
    b.cfg.update(coin_windup=wind,coin_interval=interval,coin_projectile=flight)
    return b

def branch(b,x,y):
    events=[dict(a) for a in b.plan['events']]
    for a in events:
        if a['t']>=b.cut and a.get('name') in (squad.ASH,squad.BAG) and a['t']<252:
            f=y if a['name']==squad.BAG and a['op']=='retreat' else x
            a['t']=round(a['t']+f/30,7)
    return b.fork(dict(b.plan,events=events))

def measure(b,full=False):
    r=b.run(330,pause=None if full else 251)
    trace=[e for e in b.log if 244<=e['t']<=251 and
           (e.get('id') in (54,55) and e['event'] in ('spawn','aim','coin','coin_miss','cancel')
            or e.get('source') in (54,55) and e['event']=='hit'
            or e.get('name') in (squad.ASH,squad.BAG) and e['event'] in ('death','retreat','deploy','skill'))]
    shots=[(x['id'],x['target']) for x in trace if x['event']=='coin']
    missed=[(x['id'],x['target']) for x in trace if x['event']=='coin_miss']
    expected=Counter((i,n) for i in (54,55) for n in (squad.ASH,squad.BAG))
    ok=b.done>=62 and Counter(shots)==Counter(missed)==expected
    return dict(t=b.t,done=b.done,ok=ok,trace=trace,err=b.errors[:1],leak=b.leaks[:1],
                win=full and r['outcome']=='VICTORY' and b.done==71 and b.life==1 and b.kills==57 and not b.errors)

def sample(pair):
    case,seed=pair
    a=measure(start(seed,case),True)
    return dict(seed=seed,case=case,match=a['ok'],win=a['win'],stop=a['t'],shots=[
        (x['id'],round(x['t'],4),x['target']) for x in a['trace'] if x['event']=='coin'])

def scan(task):
    seed,x=task
    b=start(seed)
    assert b.run(330,pause=245) is b
    return [(x,y) for y in range(-16,17) if measure(branch(b,x,y))['ok']]

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(sample,[(c,s) for c in ('early','hold','long','short','immediate') for s in SEEDS]+
                           [('hold',s) for s in range(50000,50032)]))
        # Fork once per row. No repeated prefix inside the second retreat sweep.
        grid=[p for row in pool.map(scan,[(50002,x) for x in range(-16,17)]) for p in row]
    for case in sorted(set(x['case'] for x in rows)):
        print(case,Counter((x['match'],x['win']) for x in rows if x['case']==case))
    print(len(grid),Counter(x for x,y in grid),Counter(y for x,y in grid))
    prefix=start(50002)
    prefix.run(330,pause=245)
    ref=measure(start(50002),True)
    assert ref==measure(branch(prefix,0,0),True)
    r6.save(DEST/'pair.json',dict(reference=ref,rows=rows,grid=grid),True)

