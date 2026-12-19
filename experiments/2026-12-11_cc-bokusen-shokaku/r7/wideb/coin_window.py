"""Explore the timing of the two throws from the upper-right Wangcai.
Local hypotheses only; no other throwers are active at this time.
"""
from ridge_late import sim

TIMES={74:(154.05,154.87),75:(152.65,153.4),76:(153.25,154.2),
       77:(150.65,152.13),78:(150.65,152.33),79:(150.65,152.5)}
def trial(b,deploy,retreat,radius,wind,delay,flight,visibility=0,*,resume=False,return_failure=False):
    a=[dict(e,t=(deploy if e['op']=='deploy' else retreat) if e.get('name')=='バグパイプ' and e['op'] in ('deploy','retreat') and 147<e['t']<156 else e['t']) for e in b.plan['events']]
    c=b.fork(dict(b.plan,events=a))
    c.cfg=dict(c.cfg,coin_radius=radius,coin_windup=wind,coin_projectile=flight)
    early=c.run(500,pause=150.55)
    if early!=c and return_failure:return c
    assert early==c
    coins=[r['t'] for r in c.log if r.get('id')==31 and r['event']=='coin']
    if not coins: return None
    # Hypothesis: the observed time from the first launch until the next aim.
    e=c.enemies[31]
    e['next']=max(e['next'],coins[0]+delay)
    if visibility:
        # Bound the deployment-to-targeting delay for this throw only.
        attack=c.hostile
        def observe(enemy):
            u=c.units.get('バグパイプ')
            if enemy['id']!=31 or not u or c.t>=deploy+visibility:
                return attack(enemy)
            original=u['p']
            try:
                u['p']=dict(original,stealth=True)
                return attack(enemy)
            finally:
                u['p']=original
        c.hostile=observe
    result=c.run(500,pause=155.65)
    if visibility:
        del c.hostile
    if resume:
        if result!=c and return_failure:return c
        assert result==c
        c.cfg=b.cfg.copy()
        return c
    return [(round(r['t'],3),r['event'],r.get('target',r.get('name'))) for r in c.log if
            (r.get('id')==31 and r['event'] in ('coin','aim','coin_miss')) or
            (r['event']=='death' and r.get('name') in ('バグパイプ','トラゴーディア') and r['t']>150)]
if __name__=='__main__':
    b=sim(2601)
    assert b.run(500,pause=147)==b
    for params in [(3.75,.6,0,.55),(3.97,.6,2.65,.18),(3.97,.6,2.7,.18),(3.97,.6,0,.18,1),(3.97,.6,0,.18,1.13)]:
        for k,times in TIMES.items():
            print(params,k,trial(b,*times,*params))
