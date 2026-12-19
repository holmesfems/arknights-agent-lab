from two102 import *

def variant(pos,t,refund):
    a=pair((7,2),202.5)
    q=[e for e in a if e['t']<208]
    if refund:q.append(dict(t=199.25,op='retreat',name='イネス'))
    if pos:q.append(dict(chart100()[53],pos=list(pos),t=t))
    return sorted(q,key=lambda e:e['t'])

def batch(seed):
    c=begin(seed)
    if c is None:return []
    d=c.fork(dict(c.plan,events=variant((),0,False)))
    if d.run(500,pause=199)!=d:return []
    out=[]
    for refund in (True,False):
        for pos in [(),(5,0),(3,1),(7,1),(7,2),(6,1),(4,0)]:
            for t in ((208.65,217.8) if pos else (0,)):
                h=d.fork(dict(d.plan,events=variant(pos,t,refund)))
                h.run(500,pause=245)
                out.append([seed,(refund,pos,t),round(h.t,3),h.errors[0]['reason'] if h.errors else h.leaks[0]['id'] if h.leaks else 'ok',h.kills])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3116,3140)),[])
    (HERE/'cash103.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (230,225,220,215,210)],k,len(g),Counter(x[3] for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:8]:print(row)
