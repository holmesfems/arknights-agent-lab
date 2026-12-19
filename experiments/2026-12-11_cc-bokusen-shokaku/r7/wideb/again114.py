"""A113: the lower stone stayed on screen while the generated stone fired."""
from search112 import *
def route114(t,r):
    q=[dict(e,t=t) if e['t']==166.5 else e for e in times(174.65,188,191.7)]
    if r:
        q=stones(q,[(r,(3,3))])
        q.append(dict(op='device',value='RemoveStone',pos=[3,3],t=r-.11,cost=0))
    return sorted(q,key=lambda e:e['t'])
def batch(seed):
    c=central(seed)
    b=cross(c,route114(164.2,0),'single')
    if b.run(500,pause=164)!=b:return []
    out=[]
    for t in (164.2,165.2,166.5):
        h=b.fork(dict(b.plan,events=route114(t,0)))
        if h.run(500,pause=168)!=h or h.checks[-1]['t']!=t or h.checks[-1].get('auto')!=(3,2):continue
        for r in (0,168.5,169.5,170.7):
            if r and r<t+4.1:continue
            d=h.fork(dict(h.plan,events=route114(t,r)));d.run(500,pause=232)
            if r and (d.errors or d.pending_stones or not any(x['t']==r and x.get('auto')==(3,2) for x in d.checks)):continue
            out.append([seed,(t,r),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,
              [(e['t'],e['pos']) for e in d.log if e['event']=='stone' and 164<e['t']<175]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3180,3204)),[])
    (HERE/'again114.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for k in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==k]
        print(k,len(g),[sum(x[2]>t for x in g) for t in (175,185,210,230)],Counter(x[3] for x in g).most_common(2))
