"""Paired test of the east stone when an enemy can occupy (8,0) at 208s."""
from ridge_late import *

def screen(seed):
 a=chart(104,(6,2),(5,0),145,151,stone_t=108.5)
 a=[dict(e,t={48:175.5,50:181,74:265.2}.get(i,e['t'])) for i,e in enumerate(a)]
 c=setup(a,seed,461 if seed%2==0 else 445)
 assert c.run(500,pause=139)==c
 c=branch(c,21,False)
 if c.run(500,pause=188.1)!=c:return []
 out=[]
 for t in [188.25,188.5,189.2]:
  q=[dict(e,t=t) if i==51 else e for i,e in enumerate(a)]
  b=c.fork(dict(c.plan,events=q))
  if b.run(500,pause=208.23)!=b:
   out.append([seed,t,'early',round(b.t,2),b.errors[0]['reason'] if b.errors else b.leaks[0]['id']])
   continue
  for pos in [(8,0),None,(7,0),(9,4),(9,3),(3,0),(3,1)]:
   w=[dict(e,pos=list(pos)) if i==58 else e for i,e in enumerate(q) if i!=58 or pos]
   d=b.fork(dict(b.plan,events=w))
   d.run(500,pause=260)
   out.append([seed,t,str(pos),round(d.t,2),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
 return out
if __name__=='__main__':
 with ProcessPoolExecutor(4) as pool:
  data=sum(pool.map(screen,range(2600,2632)),[])
 (HERE/'ridge_east.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
 for t in sorted({r[1] for r in data}):
  rows=[x for x in data if x[1]==t]
  print(t,Counter(x[2] for x in rows if x[-1]=='ok'),Counter(x[4] for x in rows if x[2]=='None'))
