from two102 import *
def schedule(man,ines):
    return sorted([dict(e,t={181:man,186.5:ines}.get(e['t'],e['t'])) for e in pair((7,2),202.5)],key=lambda e:e['t'])

def batch(seed):
    c=begin(seed,'base')
    if c is None:return []
    c.cfg=dict(c.cfg,coin_radius=3.97,coin_projectile=.18)
    out=[]
    for m in (181,183,185,187,189):
        for i in (186.5,188,189.2,190.8):
            d=c.fork(dict(c.plan,events=schedule(m,i)))
            d.run(500,pause=245)
            out.append([seed,(m,i),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,
                         next((x['t'] for x in d.log if x['event']=='kill' and x['id']==38),None)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3140,3156)),[])
    (HERE/'mantra103.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append(([sum(x[2]>t for x in g) for t in (240,230,225,220,210)],sum(bool(x[5]) for x in g),k,Counter(x[3] for x in g).most_common(2)))
    for row in sorted(scores,reverse=True)[:12]:print(row)
