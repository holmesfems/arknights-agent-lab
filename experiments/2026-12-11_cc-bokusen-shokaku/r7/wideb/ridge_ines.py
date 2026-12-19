"""Sample fine timing shifts of Ines S2 against fish 38."""
from ridge_late import *

def sweep(seed):
 a=chart(104,(6,2),(5,0),145,153.25,stone_t=108.5)
 a=[dict(e,t={42:154.2,48:175.5,50:181,74:265.2}.get(i,e['t'])) for i,e in enumerate(a)]
 b=setup(a,seed,461 if seed%2==0 else 445)
 assert b.run(500,pause=139)==b
 b=branch(b,21,False)
 if b.run(500,pause=188.1)!=b:return []
 out=[]
 for t in [188.25,188.5,188.75,189,189.2,189.4,189.6,189.8]:
  q=[dict(e,t=t) if i==51 else e for i,e in enumerate(a)]
  c=b.fork(dict(b.plan,events=q))
  c.run(500,pause=260)
  out.append([seed,t,round(c.t,2),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok',c.kills])
 return out
if __name__=='__main__':
 with ProcessPoolExecutor(4) as pool:
  data=sum(pool.map(sweep,range(2600,2632)),[])
 (HERE/'ridge_ines.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
 for t in sorted({r[1] for r in data}):
  g=[x for x in data if x[1]==t]
  print(t,Counter(x[3] for x in g))
