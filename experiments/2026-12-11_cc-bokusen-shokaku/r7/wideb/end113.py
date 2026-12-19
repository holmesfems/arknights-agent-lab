from search112 import *
def plan113(p,r,decoys):
    q=times(174.65,188,191.7)
    q=stones([e for e in q if e['t']<222],[(222.4,(9,5)),(226.6,(9,5)),(230.8,p),(235,r),(239.2,(0,2))])
    a=chart100()
    q.extend([dict(a[47],t=245),dict(a[55],t=248)])
    for t,pos in decoys:q.append(dict(a[53],pos=list(pos),t=t))
    return sorted(q,key=lambda e:e['t'])
def batch(seed):
    q=plan113((3,3),(3,1),[])
    b=cross(central(seed),q,'base')
    if b.run(500,pause=218)!=b:return []
    out=[]
    for decoys in [(),((236.4,(7,2)),),((218.4,(7,1)),(236.6,(7,2)))]:
        c=b.fork(dict(b.plan,events=plan113((3,3),(3,1),decoys)))
        if c.run(500,pause=230)!=c:
            out.append([seed,(decoys,),c.t,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'],c.kills,[]]);continue
        for p in [(3,0),(3,1),(3,2),(3,3),(4,3)]:
            for r in [(3,0),(3,1),(3,2),(3,3),(4,3)]:
                d=c.fork(dict(c.plan,events=plan113(p,r,decoys)));d.run(500,pause=275)
                out.append([seed,(decoys,p,r),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,
                  [e['name'] for e in d.deaths if e['t']>220 and '@' not in e['name']]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,[3182,3185,3193,3195,3203]),[])
    (HERE/'end113.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(sorted(data,key=lambda x:(-x[2],len(x[5]),-x[4]))[:6])
    print(Counter(r[3] for r in data))
