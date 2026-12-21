from own340_sim.up14 import *
import own340_sim.trag289 as T
from battle import cells
from functools import lru_cache
def face(d,f):
 u=d.units[TRAG]
 u['facing']=f
 u['area']=cells(u['p']['grid'],u['pos'],f)
@lru_cache(None)
def before():
 return sim16(finalplan(),108602,141.4,Video2)
@lru_cache(None)
def lateboard(b):
 s=T.make(b);s.dp=9
 face(s,'up')
 return s
def runpair(key):
 b,i=key
 if b:
  T.d=lateboard(b)
  return [b,i,T.test289((i,252.3))]
 z=before()
 out=[]
 for f in ['right','up']:
  def fix(d):
   d.rng.seed(i)
   face(d,f)
  d=move(z,sorted([dict(a,t=219)if a['t']==225 else a for a in finalplan(t3=181.64)['events']if 141.4<a['t']<=238.5],key=lambda e:e['t']),238.6,fix)
  out.append([d.t,d.kills,d.leaks[:1],str(d.errors)[:65],[(x['t'],x['name'])for x in d.log if x['event']=='death' and x['name'] in (ASC,TRAG)]])
 return [b,i,out]
if __name__=='__main__':
 keys=[(b,i)for b,start,n in ((30178,46000,100),(30202,47000,80),(0,56000,50)) for i in range(start,start+n)]
 with Pool(12)as p,(OUT/'up_direction.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(runpair,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
