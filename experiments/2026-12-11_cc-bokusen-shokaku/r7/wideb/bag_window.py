"""Training only: map the legal stone window when Bagpipe survives past 308s."""
from timing_panel import *
from wait_stone import Model
from second_clear import plan as second

def batch(seed):
    p={713:P,729:chart((178,185,189.2,202.5)),459:second(),481:second(.5,237.25)}[seed]
    b=WaitStone(dict(p,seed=seed));b.interval_f=9
    assert b.run(500,pause=308)==b
    rows=[]
    for t in [308.3]+[i/4 for i in range(1234,1279)]:
        a=[dict(e,t=t) if e.get('value')=='Stone' and 308<e['t']<318 else e for e in p['events']]
        c=b.fork(dict(b.plan,events=sorted(a,key=lambda e:e['t'])))
        r=c.run(500)
        if c.kills==57 and not c.errors:
            fixed=dict(c.plan,events=c.accepted)
            d=Model(fixed)
            r=d.run(500)
            assert r['outcome']=='VICTORY' and d.t==c.t and not d.errors
            if not any(row[-1]=='VICTORY' for row in rows):
                (HERE/f'bag_win_{seed}.json').write_text(json.dumps(fixed,ensure_ascii=False,indent=2),'utf8')
        rows.append((t,round(c.t,2),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    print(seed,Counter(r[-1] for r in rows),[r for r in rows if r[-1]=='VICTORY'][:3],flush=True)
    return rows
if __name__=='__main__':
    seeds=[713,729,459,481]
    with ProcessPoolExecutor(4) as pool:
        data=dict(zip(seeds,pool.map(batch,seeds)))
    (HERE/'bag_window.json').write_text(json.dumps(data),'utf8')
