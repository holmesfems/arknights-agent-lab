"""Evaluate the rounded winning schedule without conditioning on previous clears."""
from frame_replay import rounded,Model,HERE,json,ProcessPoolExecutor
from horizontal import chart,Counter
P=rounded(chart())
def test(seed):
    b=Model(dict(P,seed=seed))
    r=b.run(500)
    if b.kills==57:
        fixed=dict(b.plan,events=b.plan['events'][:b.done])
        c=Model(fixed)
        r=c.run(500)
        assert c.t==b.t and r['outcome']=='VICTORY'
        (HERE/f'frames_{seed}.json').write_text(json.dumps(fixed,ensure_ascii=False,indent=2),'utf8')
    return dict(seed=seed,end=b.t,kills=b.kills,outcome=r['outcome'],cause=b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else None)
if __name__=='__main__':
    print(test(729),flush=True)
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(test,range(1184,1280)))
    (HERE/'frame_panel.json').write_text(json.dumps(rows,indent=2),'utf8')
    print(Counter(r['outcome'] for r in rows),Counter(r['cause'] for r in rows),[sum(r['end']>=t for r in rows) for t in (220,260,280,300,320)])
