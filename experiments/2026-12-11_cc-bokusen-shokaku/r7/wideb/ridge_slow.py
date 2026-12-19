"""Try one extra stone before fish 38 reaches the bend."""
from ridge_late import *

def sweep(seed):
 a=chart(104,(6,2),(5,0),145,153.25,stone_t=108.5)
 a=[dict(e,t={42:154.2,48:175.5,50:181,74:265.2}.get(i,e['t'])) for i,e in enumerate(a)]
 b=setup(a,seed,461 if seed%2==0 else 445)
 assert b.run(500,pause=139)==b
 b=branch(b,21,False)
 if b.run(500,pause=179.4)!=b:return []
 out=[]
 for t,pos in [(0,None),(179.5,[8,0]),(180.5,[8,0]),(181.5,[9,0]),(182.5,[9,0]),(184,[8,0]),(185.5,[8,0]),(180,[9,2])]:
  q=a+[dict(t=t,op='device',value='Stone',cost=2,pos=pos)] if t else a
  c=b.fork(dict(b.plan,events=sorted(q,key=lambda e:e['t'])))
  c.run(500,pause=260)
  out.append([seed,t,round(c.t,2),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok',c.kills])
 return out
if __name__=='__main__':
 with ProcessPoolExecutor(4) as pool:
  data=sum(pool.map(sweep,range(2600,2632)),[])
 (HERE/'ridge_slow.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
 for t in sorted({r[1] for r in data}):
  g=[x for x in data if x[1]==t]
  print(t,Counter(x[3] for x in g))
