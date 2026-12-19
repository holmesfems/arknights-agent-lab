"""Conditional A116 late-wave test for seeds which survived to 224 s."""
from delay116 import *
from end113 import plan113
def late(seed):
    b=opening(seed)
    b.run(500,pause=161)
    for e in b.enemies.values():diagonal(e)
    b.shadow=b.shadow-b.units['イネス']['area']
    q=[dict(e,t=173.69) if e['t']==173.59 else e for e in b.plan['events'] if e['t']<222]
    q.extend(e for e in plan113((3,0),(3,2),[(224.1,(7,1))]) if e['t']>=222)
    h=b.fork(dict(b.plan,events=q))
    h.cfg=dict(h.cfg,coin_radius=3.97,coin_projectile=.18)
    return h
if __name__=='__main__':
    for seed in (3185,3208,3238,3239,3269):
        b=late(seed);b.run(500,pause=310)
        print(seed,b.t,b.kills,b.errors[:1],b.leaks[:1],[(e['t'],e['name']) for e in b.deaths if e['t']>205 and '@' not in e['name']],[(e['t'],e['target']) for e in b.log if e['event']=='coin' and e['t']>230])
