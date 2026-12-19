"""Retest A102 and late Magallan under two coin-range assumptions."""
from two102 import *

def batch(seed):
    out=[]
    for mode in ('base','single'):
        c=begin(seed,mode)
        if c is None:continue
        for radius,flight in ((4,.4),(3.97,.18)):
            for pos,t in (((6,1),182.9),((7,2),202.5),((7,2),200),((7,2),198)):
                d=c.fork(dict(c.plan,events=pair(pos,t)))
                d.cfg=dict(d.cfg,coin_radius=radius,coin_projectile=flight)
                d.run(500,pause=233)
                out.append([seed,(mode,radius,t),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                        [(round(e['t'],3),e['id'],e['target']) for e in d.log if e['event']=='coin' and e['t']>178],
                        [(round(e['t'],3),e['name']) for e in d.deaths if e['t']>=180],d.kills])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3140,3164)),[])
    (HERE/'range102.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for k in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==k]
        print(k,[sum(x[2]>t for x in g) for t in (200,210,220,225)],
              sum(sum(i==41 and n.startswith('ドローン') for t,i,n in r[4])==2 for r in g),
              Counter(t for r in g for t,n in r[5] if n=='イネス').most_common(2))
