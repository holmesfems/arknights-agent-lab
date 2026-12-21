from own340_sim.up11 import *
def finalplan(tile=True,t3=184,extra=False,no6=False):
 p=upplan(t3=t3,extra=extra)
 ev=[a for a in p['events'] if not(no6 and a['t']==50.94)]
 if tile:ev.append(stone(118.63,3,0))
 return dict(p,events=sorted(ev,key=lambda a:a['t']))
def init14():
 global z
 z=sim16(finalplan(),108602,31.2,Video2)
def run14(i):
 out=[]
 for tile,no6 in [(True,False),(True,True),(False,False)]:
  p=finalplan(tile,no6=no6)
  s=move(z,[a for a in p['events']if 31.2<a['t']<141.5],141.4,lambda a:a.rng.seed(i))
  wall=any(a['op']=='wall' and tuple(a['pos'])==(3,2) and a['t']<61 for a in s.stage.events)
  k=next((a['t']for a in s.log if a['event']=='kill' and a['id']==29),None)
  if not s.errors and not s.leaks and k:
   s=move(s,[a for a in p['events'] if 141.4<a['t']<=238.5],238.6)
  out.append([s.t,s.kills,s.dp,wall,k,str(s.errors[0]['reason'])if s.errors else s.leaks[0]['id']if s.leaks else 'ok',[(x['t'],x['name'])for x in s.log if x['event']=='death' and '@'not in x['name']]])
 return [i,out]
if __name__=='__main__':
 with Pool(12,initializer=init14)as p,(OUT/'up14.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(run14,range(55000,55100)):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
