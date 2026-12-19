"""Outcomes after preserving the recorded swap with later S2 payment."""
from dp_debt import *
from wait_stone import WaitStone
T=tune(399,2449,2653,2)
def simulate(seed):
    b=WaitStone(start(T,seed,'launch').plan);b.interval_f=9
    r=b.run(500,pause=181)
    fish=[list(pos) for pos in ((3,2),(4,2),(4,3)) if b.stage.glyphs.get(pos)=='Fish']
    if r==b:r=b.run(500)
    if b.kills==57:
        p=dict(b.plan,events=b.accepted)
        c=Model(p);r=c.run(500)
        assert r['outcome']=='VICTORY' and b.t==c.t
        (HERE/f'launch_{seed}.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),'utf8')
    return seed,fish,b.t,b.kills,b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else r['outcome']
if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(simulate,range(1376,1472)))
    (HERE/'dp_panel.json').write_text(json.dumps(rows),'utf8')
    print(Counter(r[-1] for r in rows),[sum(r[2]>=t for r in rows) for t in (181,220,240,260,280,300)],sorted(rows,key=lambda r:-r[2])[:4])
