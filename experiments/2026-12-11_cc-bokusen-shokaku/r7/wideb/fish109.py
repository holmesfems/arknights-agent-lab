from late109 import *
def stones(q,events):
    return sorted(q+[dict(chart100()[54],pos=list(p),t=t) for t,p in events],key=lambda e:e['t'])
def batch(seed):
    c=first(seed)
    if not c:return []
    out=[]
    for m,i in [(185,190.8),(189,191.7)]:
        q=variation(m,i)
        d=c.fork(dict(c.plan,events=q))
        if d.run(500,pause=208)!=d:continue
        for p in (None,(3,0),(3,1),(9,3),(9,5)):
            u=stones(q,[(208.8,p)]) if p else q
            h=d.fork(dict(d.plan,events=u))
            if h.run(500,pause=218)!=h:continue
            for r in [(3,0),(3,1),(3,2),(9,3),(9,5),(4,3)]:
                w=stones(u,[(218.2,r)])
                k=h.fork(dict(h.plan,events=w))
                if k.run(500,pause=222.3)!=k:continue
                for s in [(3,0),(3,1),(3,2),(9,3),(9,5),(0,2),None]:
                    t=stones(w,[(222.4,s)]) if s else w
                    z=k.fork(dict(k.plan,events=t));z.run(500,pause=247)
                    if not z.errors:out.append([seed,(m,p or (),r,s or ()),z.t,z.leaks[0]['id'] if z.leaks else 'ok',z.kills,
                         next((e['t'] for e in z.log if e['event']=='kill' and e['id']==39),None)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,[3143,3146,3148,3149,3151,3155]),[])
    (HERE/'fish109.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    report(data)
    print(sorted(data,key=lambda e:-e[2])[:4])
