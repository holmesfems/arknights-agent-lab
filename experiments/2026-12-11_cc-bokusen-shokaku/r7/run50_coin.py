"""Offline causal checks after adopting nearest and death releases."""
from run50_block import Trial, squad, r6, DEST, ProcessPoolExecutor
from run50 import SEEDS
from model import before_joint
from collections import Counter

# First attack wait, windup, post-launch immobility, interval, projectile, block clock.
CASES={'standard':(3,1.4,0,2,.55,'deployment'),
       'control':(3,1.4,0,2,.55,'floor'),
       'immediate':(0,1.4,0,2,.55,'floor'),
       'wind':(3,.5,0,2,.55,'floor'),
       'early':(0,.5,0,2,.55,'floor'),
       'hold':(0,.5,1.5,2,.55,'floor'),
       'short':(0,.5,1.2,1.7,.55,'floor'),
       'long':(0,.7,1.3,2,.55,'floor')}

class CoinTrial(Trial):
    measured_coins=False
    default_cancel_f={}
    def __init__(self,plan,*args,**kwargs):
        super().__init__(before_joint(plan),*args,**kwargs)
        self.legacy_coins=True  # isolate the pre-adoption experiments below

    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies[i]
        if e['coins'] and self.wait is not None:
            e['next']=self.t+self.wait

    def hostile(self,e):
        before=e['coins']
        super().hostile(e)
        if self.hold and e['coins']<before:
            e['stop']=max(e.get('stop',0),self.t+self.hold)

def evaluate(task):
    case,seed=task
    wait,wind,hold,interval,flight,mode=CASES[case]
    b=CoinTrial(dict(squad.inputs(),seed=seed))
    b.wait=None if wait==3 else wait
    b.hold,b.mode,b.fish_cost=hold,mode,2
    b.cfg.update(coin_windup=wind,coin_interval=interval,coin_projectile=flight)
    r=b.run(330)
    names={x['id']:x['name'] for x in b.log if x['event']=='spawn'}
    trace=[x for x in b.log if 132<x['t']<172 and (
        (x.get('id')==31 and x['event'] in ('spawn','block','aim','cancel','coin','kill','burst','unblock','coin_miss'))
        or (x['event'] in ('hit','guard') and (x.get('source')==31 or
                x.get('target') in (squad.INES,squad.TRAG)))
        or (x['event'] in ('death','retreat','skill') and x.get('name') in (squad.INES,squad.TRAG)))]
    return dict(case=case,seed=seed,t=b.t,outcome=r['outcome'],done=b.done,kills=b.kills,
                life=b.life,leak=b.leaks[:1],errors=b.errors[:1],
                deaths=[x for x in b.deaths if x['name'] in (squad.TRAG,squad.INES)],
                trace=trace if seed in (0,16) else [],
                last=[x['target'] for x in trace if x['event']=='coin' and x['left']==0],
                casts=[x['t'] for x in trace if x['event']=='skill' and x['name']==squad.TRAG],
                sources={i:names.get(i) for i in {x['source'] for x in trace if 'source' in x}})

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(evaluate,[(k,s) for k in CASES for s in SEEDS]))
    r6.save(DEST/'coins.json',rows,True)
    for k in CASES:
        g=[r for r in rows if r['case']==k]
        print(k,sum(bool(r['casts']) for r in g),Counter((x['outcome'],round(x['t'],2)) for x in g).most_common(5))

