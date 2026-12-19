"""When the cage survives, move Bagpipe after its expiry or retime the linked stones."""
from dp_validate import *
def held(seed):
    a=[dict(e,t=265.2) if i==74 else e for i,e in enumerate(T['events']) if i!=80]
    b=WaitStone(start(dict(T,events=a),seed,'launch').plan);b.interval_f=9
    assert b.run(500,pause=294.3)==b and (3,0) in b.reserved()
    rows=[]
    for bag in [None,297,298,299,300,301,302,303,304,305,306,307,308,309,310]:
        p=a+([dict(T['events'][80],t=bag)] if bag else [])
        for stone in ([312] if bag else range(303,316)):
            q=sorted([dict(e,t=stone) if e['t']==312 else e for e in p],key=lambda e:e['t'])
            c=b.fork(dict(b.plan,events=q));r=c.run(500)
            if c.kills==57:
                fixed=dict(c.plan,events=c.accepted)
                d=Model(fixed);r=d.run(500)
                assert r['outcome']=='VICTORY' and c.t==d.t
            rows.append((seed,bag,stone,c.t,c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        rows=sum(pool.map(held,[1378,1406,1439,1480,1513,1559]),[])
    (HERE/'dp_hold.json').write_text(json.dumps(rows),'utf8')
    print(Counter(r[-1] for r in rows),sorted(rows,key=lambda r:-r[3])[:6])
