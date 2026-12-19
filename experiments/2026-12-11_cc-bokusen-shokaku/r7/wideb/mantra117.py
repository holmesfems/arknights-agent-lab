from east117 import *
def retime(b,m):
    events=[dict(e,t={188:m,268.2:m+80.2}.get(e['t'],e['t'])) for e in b.plan['events']]
    return b.fork(dict(b.plan,events=sorted(events,key=lambda e:e['t'])))
def scan(seed):
    b=start117(seed)
    if b.run(500,pause=174.5)!=b:return []
    out=[]
    for mm in range(350,377):
        m=mm/2
        h=retime(b,m)
        h=place(h,[(260,(7,3)),(264.2,(4,3)),(268.4,(2,0)),(272.6,(5,0))])
        h.run(500,pause=340)
        out.append([seed,m,h.t,h.kills,h.errors[0]['reason'] if h.errors else h.leaks[0]['id'] if h.leaks else 'ok',[(x['name'],x['t']) for x in h.deaths if x['t']>260 and '@' not in x['name']]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,(3185,3208,3238,3269,3239)),[])
    (HERE/'mantra117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for s in sorted(set(x[0] for x in data)):
        g=[r for r in data if r[0]==s]
        print(max(g,key=lambda r:(r[2],r[3])),Counter(x[4] for x in g))
