from own340_sim.finish1704 import *
v=dict(q,events=[a for a in q['events'] if a['t']<=290])
z=fork34(c,v,264.1,adjust)
def play(start,ev,end):
 return fork34(start,dict(v,events=[a for a in start.plan['events'] if a['t']<=start.t]+ev),end)
from own340_sim.relay47 import combo
from own340_sim.relay47 import relay
from functools import lru_cache
@lru_cache(None)
def prep(x):
 return b if x<0 else play(z,[stone(267,x)],290)
def strat(k):
 if k==5:return [dict(a,t=306.4) if a['t']==304.3 else a for a in combo(301,3,317.5)]
 return [finish(322.3,341.9,True),combo(301,3,317.5),relay(301,3,317.5),combo(302,3,318.5),combo(301,4,318.5)][k]
def bench(arg):
 i,x,k=arg
 start=prep(x)
 d=fork34(start,dict(v,events=[a for a in start.plan['events'] if a['t']<=290]+strat(k)),450,None if i is None else lambda y:y.rng.seed(i))
 return [i,x,k,d.victory(),d.t,d.kills,d.leaks[:1],d.errors[:1],[(a['t'],a['event'],a.get('name')) for a in d.log if a['t']>=290 and a['event'] in ('wait','skip')]]
def batch(ids,keys,name):
 from multiprocessing import Pool
 from collections import Counter
 with Pool(3) as pool:
  rows=pool.map(bench,[(i,x,k) for x,k in keys for i in ids],chunksize=4)
 (OUT/(name+'.json')).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for x,k in keys:
  xs=[a for a in rows if a[1:3]==[x,k]]
  print(x,k,Counter('win' if a[3] else 'early' if a[4]<315 else 'late' if a[4]<330 else 'end' for a in xs),sum(bool(a[7]) for a in xs),sum(bool(a[8]) for a in xs),xs[0][3:6])
if __name__=='__main__':batch(range(2000,2100),[(-1,0),(-1,1),(2,5)],'validate47')
