from own340_sim.stone10 import *
p0=dict(v,events=[a for a in v['events'] if a['t']!=141.39])
b=sim16(p0,108602,186.8,Stone10)

def put(dp,x=1):
 ev=[a for a in p0['events'] if 186.8<a['t']<190]
 if x:ev.insert(2,stone(186.84,x,0))
 return move(b,ev,191.0,lambda a:setattr(a,'dp',dp+13))

def line(dp,x):
 s=put(dp,x)
 while not s.errors and s.dp<17 and s.t<195:
  s=move(s,[],round(s.t+.1,2))
 t=s.t
 ev=[dict(a,t=round(t+.1,2)) if a['t']==191.08 else a for a in p0['events'] if 191<=a['t']<204]
 d=move(s,ev,204.5)
 return d,t,s.dp

import own340_sim.stone10 as core
from multiprocessing import Pool
def setup():
 global q
 q=line(-1,1)[0]
def trial(i):
 core.z=q
 s=early(i,False)
 out={}
 for k,tiles in [('only',()),('both',(3,))]:
  d=s if s.leaks or s.errors else end10(start10(s,tiles))
  out[k]=report(d)
  out[k]['kal']=[e['t'] for e in d.log if e['event']=='skill' and e['t']>200 and e.get('name')=='ケルシー・エスペランタ']
 return out
if __name__=='__main__':
 with Pool(6,initializer=setup) as pool:
  r={}
  for i,o in enumerate(pool.imap(trial,range(108524,108624)),108524):
   r[i]=o
   if len(r)%10==0:(OUT/'stone187.json').write_text(json.dumps(r,ensure_ascii=False),encoding='utf8')
