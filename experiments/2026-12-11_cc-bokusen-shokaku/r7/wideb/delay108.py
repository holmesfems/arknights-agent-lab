from renew108 import *
def delay(t,cage):
    a=chart100()
    q=[dict(e,t=cage) if e['t']==174.3 else e for e in renew(0,0) if e['t']!=159.6]
    q.extend([dict(a[46],pos=[7,0],t=t),dict(a[46],t=t+4.1)])
    return sorted(q,key=lambda e:e['t'])

def batch(seed):
    a=chart100();b=replay82(sorted(a,key=lambda e:e['t']),seed);b.shape='tile'
    out=[]
    for t in (155.8,156.3,157,157.7,158.4):
        c=b.fork(dict(b.plan,events=delay(t,174.3)))
        if c.run(500,pause=174)!=c:
            out.append([seed,(t,0),c.t,c.errors[0]['reason'] if c.errors else c.leaks[0]['id']]);continue
        for cage in (174.3,175.5,176.5,177.5,178.5):
            d=c.fork(dict(c.plan,events=delay(t,cage)));d.cfg=dict(d.cfg,coin_radius=3.97,coin_projectile=.18)
            d.run(500,pause=217)
            out.append([seed,(t,cage),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3140,3152)),[])
    (HERE/'delay108.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for t in sorted(set(x[1] for x in data)):
        print(t,Counter((r[3],round(r[2],1)) for r in data if r[1]==t).most_common(2))
