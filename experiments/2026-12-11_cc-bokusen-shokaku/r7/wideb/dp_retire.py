"""Recover occupied stone deployments by withdrawing Bagpipe while she is still visible."""
from dp_late import *
def test(job):
    s,held=job
    a=sorted([dict(e,t=265.2) if i==74 else dict(e,t=299) if i==80 and held else e for i,e in enumerate(T['events'])],key=lambda e:e['t'])
    b=WaitStone(start(dict(T,events=a),s,'launch').plan);b.interval_f=9
    assert b.run(500,pause=311.8)==b
    rows=[]
    for f in range(9360,9475,6):
        q=sorted([dict(e,t=round(f/30,7)) if e['t']==312 else e for e in a]+[dict(t=311.8,op='retreat',name='バグパイプ')],key=lambda e:e['t'])
        c=b.fork(dict(b.plan,events=q));r=c.run(500)
        if c.kills==57:
            fixed=dict(c.plan,events=c.accepted)
            d=Model(fixed);r=d.run(500)
            assert d.t==c.t and r['outcome']=='VICTORY'
        rows.append((s,f,c.t,c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    jobs=[(s,h) for s,h,_,r in json.loads((HERE/'dp_late.json').read_text()) if r[0]==312]
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(test,jobs),[])
    (HERE/'dp_retire.json').write_text(json.dumps(rows),'utf8')
    print(Counter(r[-1] for r in rows),Counter(r[1] for r in rows if r[-1]=='VICTORY'))
