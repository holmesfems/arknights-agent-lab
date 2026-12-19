from check112 import *
def times(t,m,i):
    return sorted([dict(e,t={174.3:t,185:m,190.8:i}.get(e['t'],e['t'])) for e in live112()],key=lambda e:e['t'])
def batch(seed):
    c=central(seed)
    b=cross(c,live112(),'single')
    if b.run(500,pause=174)!=b or b.checks[-1]['t']!=166.5:return []
    out=[]
    for t in (174.3,174.65,175):
        d=b.fork(dict(b.plan,events=times(t,185,190.8)))
        if d.run(500,pause=181)!=d:continue
        for m in (181,185,188,191):
            for i in (190.8,191.7,193.2):
                h=d.fork(dict(d.plan,events=times(t,m,i)));h.run(500,pause=245)
                out.append([seed,(t,m,i),h.t,h.errors[0]['reason'] if h.errors else h.leaks[0]['id'] if h.leaks else 'ok',h.kills,
                    next((x['t'] for x in h.log if x.get('id')==28 and x['event']=='kill'),None)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3164,3180)),[])
    (HERE/'search112.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    report(data)
