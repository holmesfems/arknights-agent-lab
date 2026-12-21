from own340_sim.trag289 import *
import own340_sim.trag289 as M
from functools import lru_cache
@lru_cache(None)
def checkpoint(b):
 s=make(b,251.5)
 assert s.t==251.5
 print(b,s.dp,s.units[TRAG]['sp'],flush=True)
 return s
def trial(a):
 b,i,t=a
 M.d=checkpoint(b)
 return [b]+test289((i,t))
if __name__=='__main__':
 with Pool(12) as p,(OUT/'early289.jsonl').open('w',encoding='utf8') as f:
  for row in p.imap(trial,((b,i,t) for b,n in [(30178,100),(30202,80)]for i in range(50000,50000+n)for t in (251.6666667,252.3))):
   print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
