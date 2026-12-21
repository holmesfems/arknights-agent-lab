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
 for f in ('left','right','up'):
  d=s
  if not s.errors and not s.leaks:
   d=move(s,[dict(x,facing=f) if x['t']==191.08 and x['op']=='deploy' else x for x in es if 191<x['t']<=251.8],252.1)
  rows.append([i,f,d.t,d.dp,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',[(a['t'],a.get('id'))for a in d.stage.events if a.get('glyph')=='Camp' and a['op']=='write'],[x['t'] for x in d.log if x['event']=='death' and x['name']==ASC],d.kills])
 return rows
if __name__=='__main__':
 with Pool(10,initializer=init) as pool,(OUT/'up_valid.jsonl').open('w')as out:
  for rows in pool.imap(trial,range(61000,61100)):
   for row in rows:print(json.dumps(row),file=out,flush=True)
