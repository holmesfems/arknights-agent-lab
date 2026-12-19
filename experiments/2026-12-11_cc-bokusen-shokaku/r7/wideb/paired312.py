"""Controls on the same 96 seeds as adaptive312, including the horizontal route alone."""
from adaptive import WaitStone, Model, P, choose, ProcessPoolExecutor, HERE, json, Counter

def controls(seed):
    p=choose({'fish':'110'})[1]
    p=dict(p,events=[dict(e,t=312) if e['t']==308.3 else e for e in p['events']])
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    assert b.run(500,pause=198)==b
    rows={}
    for name,plan in [('original',P),('always_horizontal',p)]:
        c=b.fork(dict(plan,seed=seed))
        r=c.run(500)
        if c.kills==57 and not c.errors:
            replay=Model(dict(c.plan,events=c.accepted))
            r=replay.run(500)
            assert replay.t==c.t and r['outcome']=='VICTORY'
        rows[name]=dict(end=c.t,kills=c.kills,outcome=r['outcome'])
    return rows
if __name__=='__main__':
    data=json.loads((HERE/'adaptive312.json').read_text('utf8'))
    with ProcessPoolExecutor(10) as pool:
        for row,result in zip(data,pool.map(controls,[r['seed'] for r in data])):
            row.update(result)
    for name in ('original','always_horizontal','policy'):
        print(name,Counter(r[name]['outcome'] for r in data),[sum(r[name]['end']>=t for r in data) for t in (220,240,260,280,300)],
              [r['seed'] for r in data if r[name]['outcome']=='VICTORY'])
    (HERE/'paired312.json').write_text(json.dumps(data,indent=2),'utf8')
