"""Run 50: separate successful coin cadence from interrupted attacks."""
from run50_block import Trial,squad,r6,DEST,ProcessPoolExecutor
from run50 import SEEDS
from model import before_joint
from itertools import product
from collections import Counter

class Retry(Trial):
    measured_coins=False  # Apply experimental retry exactly once below.
    default_cancel_f={}  # Original Run 50 coin experiments before G3P measurements.
    coin_recovery_f=None  # Reproduce the historical coupled-recovery experiments.
    base_retry=False
    def __init__(self,plan,*args,**kwargs):
        super().__init__(before_joint(plan),*args,**kwargs)
    def hostile(self,e):
        before=len(self.log)
        super().hostile(e)
        if self.base_retry and e['coins'] and any(x['event']=='cancel' and x['id']==e['id']
                                                 for x in self.log[before:]):
            # Sensitivity only: no coin spent, next aim based on normal attack time.
            e['next']+= (e['interval']-self.cfg['coin_interval'])*100/e['last_speed']

def examine(task):
    frames,retry,seed=task
    b=Retry(dict(squad.inputs(),seed=seed,model=dict(coin_interval=frames/30)))
    b.mode='floor'
    b.fish_cost=2
    b.base_retry=retry
    r=b.run(330)
    trace=[x for x in b.log if 185<=x['t']<195 and
           ((x.get('id') in (40,41) and x['event'] in ('paralyze','aim','coin','cancel','coin_miss','spawn'))
             or (x['event'] in ('hit','guard') and
                 (x.get('source') in (40,41) or x.get('target') in (40,41))))]
    hits=[[round(x['t'],5) for x in trace if x.get('source')==i and x['event']=='guard'
           and x['name']==squad.TRAG] for i in (40,41)]
    mids=[x for x in b.log if x['event']=='coin_miss' and x.get('id') in (54,55) and x['t']<251]
    later=Counter((x['id'],x['target']) for x in mids)==Counter((i,n) for i in (54,55) for n in (squad.ASH,squad.BAG))
    return dict(frames=frames,base_retry=retry,seed=seed,hits=hits,
                trace=trace if seed==50002 else [],later=later,stop=b.t,err=b.errors[:1],
                strict=r['outcome']=='VICTORY' and b.done==71 and b.kills==57 and b.life==1 and not b.errors and not b.leaks)

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(examine,product((51,52,53,54,56,60),(False,True),(50002,*SEEDS))))
    r6.save(DEST/'mid.json',rows,True)
    for k,f in product((51,52,53,54,56,60),(False,True)):
        g=[x for x in rows if x['frames']==k and x['base_retry']==f]
        print(k,f,g[0]['hits'],sum(all(len(h)==2 for h in x['hits']) for x in g),
              sum(x['later'] for x in g),sum(x['strict'] for x in g))

