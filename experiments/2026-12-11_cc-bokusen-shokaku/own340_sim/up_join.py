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
 for f in ['up']:
  d=s
  if not s.errors and not s.leaks:
   d=move(s,[dict(x,facing=f) if x['t']==191.08 and x['op']=='deploy' else x for x in es if 191<x['t']<=208.26],208.4)
  if d.errors or d.leaks:return []
  for tt in (219,222,225,228):
   tail=sorted([dict(x,t=tt) if x['t']==219 else x for x in es if 208.4<x['t']<=248.2],key=lambda a:a['t'])
   q=move(d,tail,249)
   if not q.errors and not q.leaks:
    from own340_sim.trag289_board import order,remove,dep,INES
    q=move(q,[dict(remove(249.25),pos=[3,0]),dep(249.3,INES,(3,0))]+order(252.3),400)
   rows.append([i,tt,q.t,q.dp,q.errors[0]['reason'] if q.errors else q.leaks[0]['id'] if q.leaks else 'ok',q.kills])
  return rows
 return rows
if __name__=='__main__':
 with Pool(10,initializer=init) as pool,(OUT/'up_join.jsonl').open('w')as out:
  for rows in pool.imap(trial,[x[0] for x in map(json.loads,(OUT/'up_valid.jsonl').read_text().splitlines()) if x[1]=='up' and x[2]>208.4]):
   for row in rows:print(json.dumps(row),file=out,flush=True)
