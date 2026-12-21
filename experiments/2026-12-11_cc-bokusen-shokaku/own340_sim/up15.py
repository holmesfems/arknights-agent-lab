from own340_sim.up14 import *
def init15():
 global z
 z=sim16(finalplan(),108602,141.4,Video2)
def run15(arg):
 i,t,early=arg
 p=finalplan(t3=t)
 es=[dict(a,t=early)if a['t']==225 else a for a in p['events']if 141.4<a['t']<=238.5]
 s=move(z,sorted(es,key=lambda a:a['t']),238.6,lambda a:a.rng.seed(i))
 return [i,t,early,s.t,s.kills,s.dp,s.leaks[0]['id']if s.leaks else str(s.errors[0]['reason'])if s.errors else 'ok',[(x['t'],x['name'])for x in s.log if x['event']=='death' and x['name']in (ASC,TRAG)]]
if __name__=='__main__':
 keys=[(i,t,e) for i in range(56000,56050)for t,e in [(181.64,225),(181.64,219),(184,225),(184,219)]]
 with Pool(12,initializer=init15)as p,(OUT/'up15.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(run15,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
