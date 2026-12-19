"""Freeze the cross-clock training clear and test the complete plan, no selection."""
from clock_catch import *
P=earlier(5325,187)
def pair(s):
    rows=[]
    for cls in (Model,Clock):
        b=cls(dict(P,seed=s))
        r=b.run(500)
        if b.kills==57:
            p=dict(b.plan,events=b.plan['events'][:b.done])
            if cls is Clock:p['model']={'align_fish_clock':True}
            c=Model(p)
            r=c.run(500)
            assert r['outcome']=='VICTORY' and c.t==b.t
            (HERE/f'cross_{cls.__name__}_{s}.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),'utf8')
        rows.append((round(b.t,4),b.kills,b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    print('training',pair(1201),flush=True)
    with ProcessPoolExecutor(10) as pool:
        data=dict(zip(range(1280,1376),pool.map(pair,range(1280,1376))))
    (HERE/'clock_validate.json').write_text(json.dumps(data,indent=2),'utf8')
    for rs in zip(*data.values()):
        print(Counter(r[-1] for r in rs),[sum(r[0]>=t for r in rs) for t in (220,240,260,280,300)])
