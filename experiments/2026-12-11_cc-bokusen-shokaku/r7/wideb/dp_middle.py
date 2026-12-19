"""Test whether delaying the burst keeps the cage alive through the next bind."""
from dp_panel import *
DATA=json.loads((HERE/'dp_policy.json').read_text())
SEEDS=[r[0] for cause in [38,30,'enemy on stone tile',26,'VICTORY'] for r in [x for x in DATA if x[5][-1]==cause][:4]]
def chart(man,mag):
    return sorted([dict(e,t=round(man/30,7)) if e['t']==185 else dict(e,t=round(mag/30,7)) if e['t']==202.5 else dict(e,t=265.2) if i==74 else e for i,e in enumerate(T['events'])],key=lambda e:e['t'])
def setup(s,t):
    b=WaitStone(start(T,s,'launch').plan);b.interval_f=9
    assert b.run(500,pause=t)==b
    return b
def outcome(c):
    c.run(500,pause=261)
    return round(c.t,3),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'
def scan(s):
    b=setup(s,180)
    rows=[]
    for man in range(183*30,194*30,15):
        c=b.fork(dict(b.plan,events=chart(man,6075)))
        if c.run(500,pause=199)!=c:continue
        for mag in [6000,6020,6040,6075]:
            d=c.fork(dict(c.plan,events=chart(man,mag)))
            rows.append((s,man,mag,*outcome(d)))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=sum(pool.map(scan,SEEDS),[])
    (HERE/'dp_middle.json').write_text(json.dumps(rows),'utf8')
    print(Counter((x[1],x[2]) for x in rows if x[-1]=='ok').most_common(12))
