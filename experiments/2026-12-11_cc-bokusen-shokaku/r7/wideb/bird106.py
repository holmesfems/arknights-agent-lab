from last104 import *
def more(t,p):
    return route((7,1),206,214)+[dict(chart100()[54],pos=list(p),t=t)]
def batch(seed):
    c=lead(seed)
    if c is None:return []
    d=c.fork(dict(c.plan,events=route((7,1),206,214)))
    if d.run(500,pause=218)!=d:return []
    out=[]
    for p in [(0,2),(3,1),(3,0),(3,2),(4,3),(5,3),(9,3),(9,5)]:
        for t in [220.5,222.5,224.5]:
            h=d.fork(dict(d.plan,events=more(t,p)))
            h.run(500,pause=246)
            out.append([seed,(p,t),round(h.t,3),h.errors[0]['reason'] if h.errors else h.leaks[0]['id'] if h.leaks else 'ok',h.kills,
               [(e['t'],e['name']) for e in h.deaths if e['t']>220]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3140,3164)),[])
    (HERE/'bird106.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (245,240,235,230)],sum(x[2]>230 and not x[5] for x in g),k,Counter(x[3] for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:8]:print(row)
