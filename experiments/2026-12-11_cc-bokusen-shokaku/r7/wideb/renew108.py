from last104 import *

def renew(t,u):
    a=[e for e in route((7,1),206,214) if e.get('pos')!=[2,0] or e['t']<150]
    a=[e for e in a if e['t']!=166.3]
    for x in (t,u):
        if not x:continue
        a.extend([dict(op='device',value='RemoveStone',pos=[3,0],t=x-.11,cost=0),
                  dict(chart100()[46],t=x)])
    return sorted(a,key=lambda e:e['t'])

def batch(seed):
    a=chart100();b=replay82(sorted(a,key=lambda e:e['t']),seed)
    b.shape='tile'
    if b.run(500,pause=158)!=b:return []
    c=b.fork(dict(b.plan,events=inputs((7,0))))
    if c.run(500,pause=163)!=c:return []
    out=[]
    for t in (0,163.9,164.6,165,165.4,165.7):
        d=c.fork(dict(c.plan,events=renew(t,0)))
        d.run(500,pause=211)
        out.append([seed,t,d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',[(e['t'],e['id']) for e in d.log if e['event']=='slow' and e['id']==34]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3140,3152)),[])
    (HERE/'renew108.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for t in sorted(set(x[1] for x in data)):
        print(t,Counter((r[3],round(r[2],1)) for r in data if r[1]==t).most_common(4))
