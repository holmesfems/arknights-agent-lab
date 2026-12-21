from own340_sim.up14 import *
def init():
 global z
 z=sim16(finalplan(),108602,141.4,Video2)
def trial(i):
 p=finalplan(t3=181.64)
 es=[dict(x,t=219) if x['t']==225 else x for x in p['events'] if x['t']>141.4]
 es.sort(key=lambda x:x['t'])
 s=move(z,[x for x in es if x['t']<191],191,lambda d:d.rng.seed(i))
 rows=[]
 for f in ['left']:
  d=s
  if not s.errors and not s.leaks:
   d=move(s,[dict(x,facing=f) if x['t']==191.08 and x['op']=='deploy' else x for x in es if 191<x['t']<200],199.9)
  if d.errors or d.leaks:return []
  for tt in (0,200.49,204.59,210,214.2,218.4):
   tail=sorted([stone(tt,1,0) if x['t']==tt else x for x in es if 200<x['t']<=251.8],key=lambda a:a['t'])
   if tt>210:tail=sorted(tail+[stone(tt,1,0)],key=lambda a:a["t"])
   q=move(d,tail,252.1)
   rows.append([i,tt,q.t,q.dp,q.errors[0]['reason'] if q.errors else q.leaks[0]['id'] if q.leaks else 'ok',q.kills,sorted({42,43,44} - {a["id"] for a in q.log if a["event"]=="kill"})])
  return rows
 return rows
if __name__=='__main__':
 with Pool(10,initializer=init) as pool,(OUT/'up_fix.jsonl').open('w')as out:
  for rows in pool.imap(trial,[x[0] for x in map(json.loads,(OUT/'up_valid.jsonl').read_text().splitlines()) if x[1]=='left' and x[2]>199.9]):
   for row in rows:print(json.dumps(row),file=out,flush=True)
