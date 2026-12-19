"""On a still occupied (3,0), retry Bagpipe once at 299 s. Paired validation."""
from dp_validate import *
def late(seed):
    a=[dict(e,t=265.2) if i==74 else e for i,e in enumerate(T['events'])]
    b=WaitStone(start(dict(T,events=a),seed,'launch').plan);b.interval_f=9
    r=b.run(500,pause=294.3)
    held=r==b and (3,0) in b.reserved()
    def finish(c,r,tag):
        if r==c:r=c.run(500)
        if c.kills==57:
            p=dict(c.plan,events=c.accepted)
            d=Model(p);r=d.run(500)
            assert d.t==c.t and d.life==1 and r['outcome']=='VICTORY'
            (HERE/f'{tag}_{seed}.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),'utf8')
        return c.t,c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']
    if held:
        c=b.fork(dict(b.plan,events=a[:80]+a[81:]))
        prior=finish(c,c,'omit')
        if c.t<299:return seed,held,prior,prior
        d=b.fork(dict(b.plan,events=sorted([dict(e,t=299) if i==80 else e for i,e in enumerate(a)],key=lambda e:e['t'])))
        new=finish(d,d,'late')
    else:
        prior=new=finish(b,r,'late')
    return seed,held,prior,new
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(late,range(1568,1760)))
    (HERE/'dp_late.json').write_text(json.dumps(rows),'utf8')
    print(sum(r[1] for r in rows),Counter(r[2][-1] for r in rows),Counter(r[3][-1] for r in rows),[r[0] for r in rows if r[3][-1]=='VICTORY'])
