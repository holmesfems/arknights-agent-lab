"""Keep the command center through the 100s print; search decoy windows."""
from live_compare import *
from dp_panel import ProcessPoolExecutor,Counter
def chart(k,cut=106.5,bag=154.5,stone=None,closure=140.9):
    obs,_=align_ready(rows(k))
    a=recorded_actions([x for x in obs if x['id']!='reset_center2' and x['game_t']<=105.3])
    assert a[-1]['name']==T['events'][28]['name']
    times={29:cut,30:cut+1.35,31:cut+1.46,32:cut+1.46,38:closure,39:closure+.8,
           41:bag,42:bag+.8,43:max(155.7,bag+1.1),44:max(156.8,bag+2.2)}
    a+=[dict(e,t=round(times.get(i,e['t']),6)) for i,e in enumerate(T['events']) if i>=29]
    if stone:a.append(dict(T['events'][33],pos=list(stone),t=107.29))
    return dict(T,events=sorted(a,key=lambda e:e['t']))
def batch(job):
    k,stone=job
    cut=105.5 if stone else 106.5
    p=chart(k,cut,stone=stone)
    b=start(p,1791,'launch')
    out=[]
    if b.run(500,pause=140)!=b:
        return [[k,stone,None,b.t,b.kills,b.errors[:1] or b.leaks[:1]]]
    for closure in [140.85,141]:
        for bag in [154.5,155,155.5,156,157]:
            a=chart(k,cut,bag,stone,closure)
            c=b.fork(dict(b.plan,events=a['events']))
            c.run(500,pause=181)
            out.append([k,stone,[closure,bag],c.t,c.kills,c.errors[:1] or c.leaks[:1]])
    return out
if __name__=='__main__':
    jobs=[(k,q) for k in (59,60,62,64) for q in (None,(7,3),(6,2),(7,2),(6,4))]
    with ProcessPoolExecutor(5) as pool:
        data=sum(pool.map(batch,jobs),[])
    print(Counter(round(r[3],2) for r in data),sorted(data,key=lambda r:-r[3])[:3])
    (HERE/'live_center.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
