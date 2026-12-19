from wall104 import *

def batch(seed):
    out=[]
    for mode in ('base','single'):
        c=begin(seed,mode)
        if c is None:continue
        c.cfg=dict(c.cfg,coin_radius=3.97,coin_projectile=.18)
        for m,i in [(188,191.4),(181,186.5),(181,190.8),(181,191.4),(181,191.7),(181,192.5),(181,193.5),(181,194.5)]:
            d=c.fork(dict(c.plan,events=tail(m,i,(8,0),214.5)))
            d.run(500,pause=245)
            out.append([seed,(mode,m,i),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,
              [e['t'] for e in d.log if e['event']=='coin' and e['id']==41 and 'ドローン' in e['target']]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3140,3164)),[])
    (HERE/'early105.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for k in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==k]
        print(k,[sum(x[2]>t for x in g) for t in (185,200,210,220,225,230)],sum(len(x[5])>=2 for x in g),Counter(x[3] for x in g).most_common(2))
