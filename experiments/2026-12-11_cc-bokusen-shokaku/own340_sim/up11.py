from own340_sim.up9 import *
K=(129.8333333,134.8333333,133.81,134.9333333)
def upplan(st=33.2,j=42.7,t2=103.3,t3=181.64,extra=False,b=False):
 p=build9(K,st,j,t2)
 ev=[dict(a,t=t3)if a['t']==181.64 else dict(a,t=141.74)if a['t']==141.5 else a for a in p['events']]
 if extra:ev.append(stone(141.7,8,0))
 if b:
  ev.insert(next(i for i,e in enumerate(ev)if e['t']==186.95),stone(186.84,1,0))
 return dict(p,events=sorted(ev,key=lambda a:a['t']))
def init11():
 global z
 z=sim16(upplan(),108602,141.4,Video2)
def trial11(args):
 i,t3,extra,b=args
 es=[a for a in upplan(t3=t3,extra=extra,b=b)['events']if 141.4<a['t']<=238.5]
 s=move(z,es,238.6,lambda a:a.rng.seed(i))
 return [i,t3,extra,b,s.t,s.kills,s.dp,s.leaks[0]['id']if s.leaks else str(s.errors[0]['reason'])if s.errors else 'ok',[(x['t'],x['name'])for x in s.log if x['t']>140 and x['event']=='death' and '@' not in x['name']]]
if __name__=='__main__':
 keys=[(i,t,e,b)for i in range(54000,54030)for t in [173.4,177.5,181.64,184]for e,b in [(0,0),(1,0),(1,1)]]
 with Pool(12,initializer=init11) as p,(OUT/'up11.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(trial11,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
