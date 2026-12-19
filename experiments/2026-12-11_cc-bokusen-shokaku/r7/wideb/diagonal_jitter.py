"""Check single-input sensitivity after the early decision on the 474 replay."""
from two_routes import HERE,json,Model,Counter,ProcessPoolExecutor
P=json.loads((HERE/'two_routes_474.json').read_text('utf8'))
def batch(t):
    b=Model(P)
    assert b.run(500,pause=t-.15)==b
    rows=[]
    for delta in (-3,-1,1,3):
        a=[dict(e,t=round(t+delta/30,7)) if e['t']==t else e for e in P['events']]
        c=b.fork(dict(P,events=sorted(a,key=lambda x:x['t'])))
        r=c.run(500)
        if c.kills==57 and r['outcome']=='UNKNOWN':
            replay=Model(dict(c.plan,events=c.plan['events'][:c.done]))
            r=replay.run(500)
            assert replay.t==c.t and r['outcome']=='VICTORY'
        rows.append((t,delta,r['outcome'],round(c.t,3),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else None))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        rows=sum(pool.map(batch,[177.95,190.75,201.5,202.93,218.25,236.4,237.35,248.01,250,255,267,312]),[])
    (HERE/'diagonal_jitter.json').write_text(json.dumps(rows),'utf8')
    for step in (1,3):print(step,Counter(x[2] for x in rows if abs(x[1])==step),[(t,d) for t,d,r,*_ in rows if abs(d)==step and r!='VICTORY'])
