"""Fresh validation of 265.2s Mantra with visible deployment checks."""
from dp_panel import *
def run(s,frame=7956):
    a=[dict(e,t=round(frame/30,7)) if i==74 else dict(e,t=round(max(10418,frame+2410)/30,7)) if i==89 else e for i,e in enumerate(T['events'])]
    p=start(dict(T,events=sorted(a,key=lambda e:e['t'])),s,'launch').plan
    b=WaitStone(p);b.interval_f=9
    r=b.run(500,pause=294.3)
    held=False
    if r==b:
        held=(3,0) in b.reserved()
        if held:b=b.fork(dict(p,events=[e for e in p['events'] if e['t']!=294.3]))
        r=b.run(500)
    if b.kills==57:
        fixed=dict(p,events=b.accepted)
        c=Model(fixed);r=c.run(500)
        assert r['outcome']=='VICTORY' and b.t==c.t and c.life==1
        (HERE/f'paid_{s}_{frame}.json').write_text(json.dumps(fixed,ensure_ascii=False,indent=2),'utf8')
    return s,held,b.t,b.kills,b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else r['outcome']
if __name__=='__main__':
    print('training',[run(s,f) for s,f in [(1379,7956),(1422,8304),(1466,8172)]],flush=True)
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(run,range(1472,1568)))
    (HERE/'dp_validate.json').write_text(json.dumps(rows),'utf8')
    print(Counter(x[-1] for x in rows),[sum(x[2]>=t for x in rows) for t in (220,240,260,280,300)],sorted(rows,key=lambda r:-r[2])[:4])
