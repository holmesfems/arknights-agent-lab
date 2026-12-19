from late116 import *
def batch(seed):
    b=late(seed)
    if b.run(500,pause=226.5)!=b:return []
    out=[]
    for t in (226.6,227.5,228.5):
        for p in [(3,0),(3,3),(9,5),(4,3)]:
            q=[dict(e,t=t,pos=list(p)) if e['t']==226.6 else e for e in b.plan['events']]
            h=b.fork(dict(b.plan,events=q))
            if h.run(500,pause=230.7)!=h:continue
            for r in [(3,0),(3,3),(9,5),(4,3),(3,2)]:
                a=[dict(e,t=round(e['t']+t-226.6,2),pos=list(r) if e['t']==230.8 else e['pos']) if e['t'] in (230.8,235,239.2) else e for e in q]
                d=h.fork(dict(h.plan,events=a))
                d.run(500,pause=300)
                out.append([seed,t,p,r,d.t,d.kills,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',[(x['t'],x['name']) for x in d.deaths if x['t']>226 and '@' not in x['name']]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        data=sum(pool.map(batch,(3185,3208,3238,3239,3269)),[])
    (HERE/'central116.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for seed in sorted(set(x[0] for x in data)):print(max((x for x in data if x[0]==seed),key=lambda x:x[4]))
    print(Counter(x[6] for x in data))
