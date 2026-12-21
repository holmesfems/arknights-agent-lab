from own340_sim.up14 import *
def init():
 global z
 z=sim16(finalplan(),108602,141.4,Video2)
def trial(i):
 p=finalplan(t3=181.64)
 es=[dict(x,t=219) if x['t']==225 else x for x in p['events'] if x['t']>141.4]
 es.sort(key=lambda x:x['t'])
 s=move(z,[x for x in es if x['t']<=172],172,lambda d:d.rng.seed(i))
 if s.errors or s.leaks:return []
 rows=[]
 for tt in (174,178,180,181.64,182,183,184,186):
  ev=sorted([dict(x,t=tt) if x['t']==181.64 else x for x in es if 172<x['t']<=251.8],key=lambda a:a['t'])
  q=move(s,ev,252.1)
  rows.append([i,tt,q.t,q.dp,q.errors[0]['reason'] if q.errors else q.leaks[0]['id'] if q.leaks else 'ok',q.kills,sorted({42,43,44} - {a["id"] for a in q.log if a["event"]=="kill"})])
 return rows
 return rows
if __name__=='__main__':
 with Pool(10,initializer=init) as pool,(OUT/'up_left.jsonl').open('w')as out:
  for rows in pool.imap(trial,range(62000,62032)):
   for row in rows:print(json.dumps(row),file=out,flush=True)
