"""Offline conditional replay. See FINISH47.md for assumptions."""
from own340_sim.pairs1704 import OUT, adjust, base, fork34, json, variant
q=variant(asc=264,tile=None)
q['events']=sorted([dict(e,t=225.) if e['t']==219.16 else e for e in q['events'] if e['t']!=285.6],key=lambda e:e['t'])
c=fork34(base,q,238.6,lambda z:z.rng.seed(108565))
b=fork34(c,q,290,adjust)
def ethan(t):return dict(t=t,op='skill',name='イーサン',slot=2)
def stone(t,x=3,y=0):return dict(t=t,op='device',value='Stone',pos=[x,y])
def ret(t,n='ウァン'):return dict(t=t,op='retreat',name=n)
def dep(t,n='サイラッハ',pos=(4,0)):return dict(t=t,op='deploy',name=n,pos=list(pos),facing='right')
def skill(t,n):return dict(t=t,op='skill',name=n,slot=b.load[n])
def first(n='イネス',t=299):return [ethan(290.1),ret(291.5),dep(t,n,(3,0))]
def finish(t=325,mantra=341.8,again=False):
 return first()+[skill(t,'トラゴーディア'),skill(t+.1,'アスカロン'),skill(mantra,'マントラ')]+([ethan(346)] if again else [])
def check(ev,seed=None):
 v=dict(q,events=[a for a in q['events'] if a['t']<=290]+ev)
 return fork34(b,v,450, None if seed is None else lambda z:z.rng.seed(seed))
def trial(seed):
 d=check(finish(again=True),seed)
 return dict(seed=seed,win=d.victory(),t=d.t,kills=d.kills,leak=d.leaks,errors=d.errors)
if __name__=='__main__':
 from multiprocessing import Pool
 from collections import Counter
 ev=finish(again=True)
 d=check(ev)
 assert d.victory() and not d.errors and not d.leaks
 assert not any(x['event'] in ('wait','skip') and x['t']>=290 for x in d.log)
 with Pool(3) as pool:
  rows=pool.map(trial,range(1000,1060))
 data=dict(operations=ev,win=d.victory(),end=d.t,kills=d.kills,actions=[x for x in d.actions if x['action']['t']>=290],log=[x for x in d.log if x['t']>=290 and x['event'] in ('death','skill','kill','retreat','deploy','wait','skip')],trials=rows)
 (OUT/'finish1704.json').write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
 print(d.t,d.kills,Counter('win' if x['win'] else x['leak'][0]['id'] if x['leak'] else 'error' for x in rows))
