from trap110 import *
def batch(job):
    seed,mode,t=job
    c=central(seed)
    q=[e for e in change(t) if e['t']<222]
    b=cross(c,q,mode)
    if b.run(500,pause=222)!=b:return []
    out=[]
    for p in [(9,5),(9,3),(3,1),(3,0)]:
        r=stones(q,[(222.4,p)])
        d=b.fork(dict(b.plan,events=r))
        if d.run(500,pause=226.5)!=d:continue
        for y in [(3,0),(3,1),(3,2),(3,3),(0,2),(9,5)]:
            s=stones(r,[(226.6,y)])
            k=d.fork(dict(d.plan,events=s))
            if k.run(500,pause=230.7)!=k:continue
            for z in [(3,0),(3,1),(3,2),(3,3),(0,2),(4,3)]:
                w=stones(s,[(230.8,z)])
                h=k.fork(dict(k.plan,events=w))
                h.run(500,pause=245)
                if not h.errors:
                    out.append([job,(p,y,z),h.t,h.leaks[0]['id'] if h.leaks else 'ok',h.kills,
                       [e['name'] for e in h.deaths if e['t']>220 and '@' not in e['name']],h.dp])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,[(3143,'single',174.8),(3148,'base',174.8),(3142,'base',174.3),(3151,'base',174.3)]),[])
    (HERE/'air110.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(sorted(data,key=lambda x:(-x[2],len(x[5]),-x[4]))[:6])
    print(Counter(r[3] for r in data))
