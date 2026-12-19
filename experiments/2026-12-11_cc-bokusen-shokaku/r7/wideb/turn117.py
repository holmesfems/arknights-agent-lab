from audit117 import *
def adjust(b,t,u,v):
    change={226.6:t,230.8:max(230.8,t+4.1),235:u,239.2:max(239.2,u+4.1),245:v}
    a=[dict(e,t=round(change.get(e['t'],e['t']),3)) for e in P['events']]
    return b.fork(dict(b.plan,events=sorted(a,key=lambda e:e['t'])))
def scan(seed):
    b=replay(seed)
    if b.run(500,pause=226.4)!=b:return []
    out=[]
    for t in (226.5,226.6,226.7,226.9,227.1,227.3,227.5,227.7,228):
        h=adjust(b,t,236.4,245)
        if h.run(500,pause=234.8)!=h:continue
        for u in (234.9,235,235.2,235.5,235.8,236.1,236.4,236.7):
            if u<max(t+8.2,234.9)-1e-6:continue
            c=adjust(h,t,u,245)
            if c.run(500,pause=243.8)!=c:continue
            for v in (244,245):
                z=adjust(c,t,u,v)
                out.append([seed,t,u,v]+report(z))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,(3305,3315,3341,3394,3185)),[])
    (HERE/'turn117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(len(data),Counter(x[6] for x in data))
    print([x for x in data if x[0]!=3185 and x[6]=='VICTORY'][:4])
