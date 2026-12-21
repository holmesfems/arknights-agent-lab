from own340_sim.up11 import *
def init12():
 global z
 z=sim16(upplan(),108602,31.2,Video2)
def trial12(arg):
 i,skip=arg
 ev=[a for a in upplan()['events']if 31.2<a['t']<141.5 and a['t'] not in skip]
 d=move(z,ev,141.4,lambda a:a.rng.seed(i))
 saw=any(a['op']=='wall' and tuple(a['pos'])==(3,2) and a['t']<61 for a in d.stage.events)
 k=next((x['t']for x in d.log if x['event']=='kill' and x['id']==29),None)
 if k and not d.errors and not d.leaks:
  extra=d.dp>=-3
  es=[a for a in upplan(extra=extra)['events']if 141.4<a['t']<238.6]
  d=move(d,es,238.6)
 return [i,skip,d.t,d.kills,d.dp,saw,k,str(d.errors[0]['reason'])if d.errors else d.leaks[0]['id']if d.leaks else 'ok',[(x['t'],x['name'])for x in d.log if x['event']=='death' and '@'not in x['name']]]
if __name__=='__main__':
 keys=[(i,s)for i in range(53000,53100)for s in [[],[50.94],[55.06],[50.94,55.06]]]
 with Pool(12,initializer=init12) as p,(OUT/'up12.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(trial12,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
