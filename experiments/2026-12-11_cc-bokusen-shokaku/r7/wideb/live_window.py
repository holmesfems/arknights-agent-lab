"""Probe the two coin shots with an earlier second Closure and later final stone."""
from live_center import *
from dp_panel import WaitStone
def test(job):
    k,horse=job
    p=chart(k,105.5 if horse else 106.5,154.55,(6,2) if horse else None,140.5)
    a=[dict(e,t=70.4) if e['op']=='skill' and 70<=e['t']<=71 else e for e in p['events']]
    b=WaitStone(start(dict(T,events=a),1791,'launch').plan);b.interval_f=9
    if b.run(500,pause=114)!=b:return [[job,b.t,b.errors]]
    out=[]
    for delay in [0,.3,.6,1,1.4,1.8]:
        q=[dict(e,t=round(e['t']+delay,6)) if 114<=e['t']<=135 else e for e in a]
        c=b.fork(dict(b.plan,events=q))
        if c.run(500,pause=141)!=c:continue
        for t in (141.25,141.5,141.75,142,142.25):
            plan=[dict(e,t=t) if e['t']==141.3 else e for e in q]
            d=c.fork(dict(c.plan,events=plan));d.run(500,pause=181)
            shots=[(r['t'],r['target']) for r in d.log if r['event']=='coin' and r['id']==31]
            out.append([job,d.t,d.errors[:1] or d.leaks[:1],delay,t,shots,d.kills])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool:
        data=sum(pool.map(test,[(k,h) for k in (59,60,62,64,66) for h in [False,True]]),[])
    print(len(data),sum(x[1]>180 for x in data),sorted(data,key=lambda r:-r[1])[:3])
    (HERE/'live_window.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
