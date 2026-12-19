from mantra117 import *
def two(h,t,p,r,mag=254):
    a=[dict(x,t=mag) if x.get('name')=='マゼラン' and x['t']>=248 else x for x in h.plan['events'] if x['t'] not in (258,259.2,259.88) and not (x['t']>=199 and x.get('value')=='Drone')]
    a+=[dict(t=at,op='device',value='Drone',pos=list(pos),cost=3) for at,pos in [(t,(7,1)),(t+18.15,p),(t+36.3,r)]]
    return h.fork(dict(h.plan,events=sorted(a,key=lambda x:x['t'])))
def scan(job):
    seed,m=job
    b=start117(seed);b.run(500,pause=174.5)
    h=retime(b,m)
    if h.run(500,pause=198.8)!=h:return []
    out=[]
    for t in (199,199.5,200,200.5,201,201.5):
        d=two(h,t,(7,1),(7,2))
        if d.run(500,pause=217)!=d:continue
        for p,r in [((7,1),(7,2)),((7,2),(7,1)),((7,1),(7,3)),((7,0),(7,2))]:
            z=two(d,t,p,r)
            if z.run(500,pause=247.9)!=z:continue
            for mag in (248,250,252,255,260):
                c=two(z,t,p,r,mag)
                c.run(500,pause=330)
                out.append([job,t,p,r,mag,c.t,c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok',[(e['t'],e['target']) for e in c.log if e['event']=='coin' and e['t']>220]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,[(3185,182.5),(3185,188),(3269,188),(3238,187.5)]),[])
    (HERE/'double117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(len(data),Counter(sum('ドローン' in n for _,n in x[-1]) for x in data))
    for s in sorted(set(x[0] for x in data)):
        g=[r for r in data if r[0]==s]
        print(max(g,key=lambda r:(r[5],r[6])))
