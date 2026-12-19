"""Offline opening sensitivity. No observed values in combat logic."""
from goal5_run50 import Monitor,DEST,squad,observations,align,dump,SEEDS,ProcessPoolExecutor
from utility import S,thirteen,read_rows
from battle import INES,MANTRA
from itertools import product


class Probe(Monitor):
    def jump(self,e,m):
        begin=len(self.pending)
        super().jump(e,m)
        pair=self.pending[begin:]
        if len(pair)==2:
            self.record('pair',origin=e['id'],dst=pair[1][-1][0]['id'])

    def advance(self,dt):
        before={k:u.get('paid',0) for k,u in self.units.items()}
        super().advance(dt)
        for k,u in self.units.items():
            if u.get('paid',0)>before.get(k,0):
                self.record('payout',name=k,paid=u['paid'])

def run(task):
    trial,seed,delay,*extra=task
    if trial==50:
        plan,obs=squad.inputs(),observations()
    else:
        plan,log=thirteen(trial)
        obs=[];index=0
        for x,raw in zip(log,read_rows('G3S'+str(trial))):
            action=raw['op'] not in ('run','until') and not raw.get('error')
            obs.append(dict(t=x['t'],key=x['id'],index=index,action=action,
                            observed={k:x[k] for k in ('dp','kills','slots')}))
            index+=int(action)
            if x['t']>32:break
    b=Probe(dict(plan,seed=seed));b.mode='deployment';b.fish_cost=2;b.calls=[];b.ines_wait_f=delay;b.ash_defer=bool(extra)
    obs=[o for o in obs if o['t']<=32]
    for o in obs:
        if o['action']:assert plan['events'][o['index']]['t']==o['t']
    b.run(33,samples=sorted({o['t'] for o in obs}|{19.1,24.36,27.1,28.5,29.2}))
    rows,_=align(obs,b)
    dp=[(o['key'],o['observed']['dp'],o['pred']['dp']) for o in rows if o['observed']['dp'] is not None and o['pred']]
    hits=[x for x in b.log if x['event']=='hit' and x['source']==INES]
    recall=[x for x in b.log if x['event']=='recall_hit']
    out=dict(trial=trial,seed=seed,delay=delay,defer=b.ash_defer,errors=b.errors,done=b.done,
        matched=sum(a==p for _,a,p in dp),n=len(dp),absolute=sum(abs(a-p) for _,a,p in dp),
        dpdiff=[x for x in dp if x[1]!=x[2]],normal=[round(x['t'],4) for x in hits[len(recall):]],
        kills=[(round(x['t'],4),x['id']) for x in b.log if x['event']=='kill' and x['id']<len(squad.DATA['spawns'])],
        hp={x['t']:{i:e['hp'] for i,e in x['enemies'].items() if i in ('4','1','0')} for x in b.frames if x['t'] in (19.1,24.36,27.1,28.5,29.2)},
        pairs=[(round(x['t'],4),x['origin'],x['dst']) for x in b.log if x['event']=='pair'])
    if trial==50 and seed==0 and delay in (0,38):
        out['trace']=[x for x in b.log if x['event'] in ('income','payout','recall_hit','kill','cancel','pair') or
          x['event']=='attack' and x.get('name')==MANTRA or x['event']=='hit' and x['target'] in (0,1,4)]
    return out

def full(task):
    seed,delay,defer=task
    b=Probe(dict(squad.inputs(),seed=seed));b.mode='floor';b.fish_cost=2;b.calls=[]
    b.ines_wait_f=delay;b.ash_defer=defer
    r=b.run(330)
    return dict(seed=seed,delay=delay,defer=defer,stop=b.t,kills=b.kills,outcome=r['outcome'],
        errors=b.errors[:1],leak=b.leaks[:1])

if __name__=='__main__':
    tasks=list(product([50],[50002,*SEEDS],[0,38]))+list(product(S,[0],[0,38]))+[(50,0,d) for d in [35,36,37,39,40,41]]
    tasks+=list(product([50,*S],[0],[0,38],[True]))
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(run,tasks))
        panel=list(pool.map(full,product([50002,*SEEDS],[0,38],[False,True])))
        dump('opening_full.json',panel)
    dump('opening.json',rows)
    for r in rows:
        if r['defer']:print(r['trial'],r['delay'],r['matched'],r['n'],r['absolute'],r['dpdiff'][:3],r['kills'][:3])

