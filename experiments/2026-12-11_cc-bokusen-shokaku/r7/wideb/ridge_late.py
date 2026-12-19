"""Screen cage, Mantra and Ines timing against the second ridge print."""
from ridge_turn import *
def sim(seed):
 a=chart(104,(6,2),(5,0),145,154.05,stone_t=108.5)
 c=setup(a,seed,461 if seed%2==0 else 445)
 c.run(500,pause=139)
 return branch(c,21,False)

from six import ProcessPoolExecutor,Counter,product

def batch(seed):
 b=sim(seed)
 if b.run(500,pause=175)!=b:return []
 out=[]
 for cage,man in product([175.5,176.8,178,179.4,181,183,185.5],[181,183,185,187,189]):
  q=[dict(e,t={48:cage,50:man}.get(i,e['t'])) for i,e in enumerate(b.plan['events'])]
  c=b.fork(dict(b.plan,events=sorted(q,key=lambda e:e['t'])))
  if c.run(500,pause=189.1)!=c:continue
  for ines in [189.2,190,191.5,193]:
   a=[dict(e,t=ines) if i==51 else e for i,e in enumerate(q)]
   d=c.fork(dict(c.plan,events=sorted(a,key=lambda e:e['t'])))
   d.run(500,pause=260)
   death=[r['name'] for r in d.log if r['event']=='death' and r['name'] in ('トラゴーディア','イネス')]
   wall=any(r['op']=='wall' and r['pos']==(6,0) and r['t']>220 for r in d.stage.events)
   out.append([[seed,cage,man,ines],round(d.t,2),d.kills,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',wall,death])
   if d.t<190:break
 return out
if __name__=='__main__':
 with ProcessPoolExecutor(4) as pool:
  data=sum(pool.map(batch,[2401,2402,2403,2406,2408,2413]),[])
 print(len(data),Counter(x[3] for x in data),sum(x[4] for x in data),sorted(data,key=lambda r:-r[1])[:4])
 (HERE/'ridge_late.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
