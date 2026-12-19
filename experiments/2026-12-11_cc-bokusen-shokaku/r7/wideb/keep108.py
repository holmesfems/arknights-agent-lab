"""Place the stone immediately after Ines S2 before #31 enters (7,0)."""
from delay108 import *

def keep(t):
    q=delay(155.8,174.3)
    q=[dict(e,t=t) if e['t']==155.8 else dict(e,t=159.6) if abs(e['t']-159.9)<.01 else dict(e,t=181) if e['t']==188 else dict(e,t=190.8) if e['t']==191.4 else e for e in q]
    q.extend([dict(chart100()[54],t=196.1,pos=[9,5]),dict(op='skill',name='クロージャ',slot=2,t=211.6)])
    return sorted(q,key=lambda e:e['t'])

def batch(seed):
    out=[]
    for t in (154.15,155.1):
        q=keep(t)
        b=replay82(q,seed);b.shape='tile'
        assert b.checks[-1]['ok']
        b.cfg=dict(b.cfg,coin_radius=3.97,coin_projectile=.18)
        b.run(500,pause=245)
        out.append([seed,t,b.t,b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else 'ok',b.kills])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3140,3152)),[])
    (HERE/'keep108.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for t in (154.15,155.1):
        g=[x for x in data if x[1]==t]
        print(t,Counter(r[3] for r in g),[sum(x[2]>k for x in g) for k in (190,210,220,230,240)])
