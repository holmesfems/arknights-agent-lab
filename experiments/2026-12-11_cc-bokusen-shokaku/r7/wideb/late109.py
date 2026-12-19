from keep108 import *
def variation(m,i):
    return sorted([dict(e,t={181:m,190.8:i}.get(e['t'],e['t'])) for e in keep(154.15)],key=lambda e:e['t'])
def first(seed):
    q=keep(154.15)
    b=replay82(q,seed);b.shape='tile'
    assert b.checks[-1]['ok'] and not b.checks[-1]['same']
    b.cfg=dict(b.cfg,coin_radius=3.97,coin_projectile=.18)
    if b.run(500,pause=180)==b:return b
def batch(seed):
    c=first(seed)
    if not c:return []
    out=[]
    for m in (181,183,185,187,189):
        for i in (186.5,188,189.5,190.8,191.7):
            q=variation(m,i)
            d=c.fork(dict(c.plan,events=q))
            d.run(500,pause=247)
            out.append([seed,(m,i),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,
             next((e['t'] for e in d.log if e['event']=='kill' and e['id']==38),None)])
    return out
def report(data):
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (240,235,230,220,210)],sum(bool(x[5]) for x in g),k,Counter(x[3] for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:9]:print(row)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3140,3156)),[])
    (HERE/'late109.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    report(data)
