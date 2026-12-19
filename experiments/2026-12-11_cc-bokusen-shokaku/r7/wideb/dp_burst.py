"""Sweep Mantra's last activation while retaining the cage if it covers the bait tile."""
from dp_panel import *
def train(s):
    b=WaitStone(start(T,s,'launch').plan);b.interval_f=9
    assert b.run(500,pause=258)==b
    rows=[]
    for frame in range(260*30,279*30,12):
        a=sorted([dict(e,t=round(frame/30,7)) if i==74 else e for i,e in enumerate(T['events'])],key=lambda e:e['t'])
        c=b.fork(dict(b.plan,events=a))
        held=False
        r=c.run(500,pause=294.3)
        if r==c:
            held=(3,0) in c.reserved()
            if held:c=c.fork(dict(c.plan,events=[e for e in a if e['t']!=294.3]))
            r=c.run(500)
        if c.kills==57:
            p=dict(c.plan,events=c.accepted)
            d=Model(p);r=d.run(500)
            assert r['outcome']=='VICTORY' and c.t==d.t
            (HERE/f'burst_{s}_{frame}.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),'utf8')
        rows.append((s,frame,held,c.t,c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    seeds=[r[0] for r in json.loads((HERE/'dp_panel.json').read_text()) if r[2]>260]
    with ProcessPoolExecutor(8) as pool:
        rows=sum(pool.map(train,seeds),[])
    (HERE/'dp_burst.json').write_text(json.dumps(rows),'utf8')
    print(Counter(x[-1] for x in rows),sorted(rows,key=lambda r:-r[3])[:6])
