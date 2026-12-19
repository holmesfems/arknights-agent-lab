"""Independent seed check of the one-reset opening, no diagnostic position shifts."""
from live_window import *
from dp_panel import Model
def run(seed):
    p=chart(66,106.5,154.55,None,140.5)
    a=[dict(e,t=70.4) if e['op']=='skill' and 70<=e['t']<=71 else
       dict(e,t=141.5) if e['t']==141.3 else dict(e,t=265.2) if e['t']==T['events'][74]['t'] else e for e in p['events']]
    b=WaitStone(start(dict(T,events=a),seed,'launch').plan);b.interval_f=9
    r=b.run(500,pause=294.3)
    if r==b:
        if (3,0) in b.reserved():
            q=[dict(e,t=299) if e['t']==294.3 else e for e in a]
            b=b.fork(dict(b.plan,events=sorted(q,key=lambda e:e['t'])))
        r=b.run(500)
    if b.kills==57:
        fixed=dict(b.plan,events=b.accepted)
        d=Model(fixed);r=d.run(500)
        assert d.t==b.t and r['outcome']=='VICTORY'
        (HERE/f'live_check_{seed}.json').write_text(json.dumps(fixed,ensure_ascii=False,indent=2),'utf8')
    return seed,b.t,b.kills,b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else r['outcome']
if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool:
        data=list(pool.map(run,range(2200,2296)))
    print(Counter(x[-1] for x in data),[sum(x[1]>=t for x in data) for t in (181,220,260,300)],sorted(data,key=lambda x:-x[2])[:3])
    (HERE/'live_check.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
