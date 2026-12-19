"""Paired full-length checks of middle timings on unseen seeds."""
from ridge_late import *

def full(seed):
 b=sim(seed)
 b.run(500,pause=175)
 out=[]
 for cage,man,ines in [(178,185,189.2),(178,185,190),(175.5,181,189.2),(175.5,185,189.2),(175.5,181,190)]:
  q=[dict(e,t={48:cage,50:man,51:ines}.get(i,e['t'])) for i,e in enumerate(b.plan['events'])]
  c=b.fork(dict(b.plan,events=sorted(q,key=lambda e:e['t'])))
  if b.leaks or b.errors: c=b
  else:c.run(500)
  out.append([[cage,man,ines],seed,round(c.t,2),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'clear' if c.kills==57 and c.life==1 else 'other'])
 return out

if __name__=='__main__':
 with ProcessPoolExecutor(4) as pool:
  data=sum(pool.map(full,[2408,*range(2500,2596)]),[])
 (HERE/'ridge_full.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
 print(data[:5])
 for variant in sorted(set(tuple(x[0]) for x in data)):
  g=[x for x in data if tuple(x[0])==variant and x[1]!=2408]
  print(variant,[sum(x[2]>t for x in g) for t in [180,215,250,290,350]],Counter(x[4] for x in g))
 print([r for r in data if r[2]>260][:10])
