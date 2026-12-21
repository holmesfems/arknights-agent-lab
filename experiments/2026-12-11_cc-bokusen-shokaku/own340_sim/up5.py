from own340_sim.up4 import *
def setup5():
 global starts
 starts=[sim16(plan(u),108602,31.2,Video2)for u in (False,True)]
def candidate(t=33.2,j=42.7):
 return ev4((t,j,57.82))
def run5(i):
 res=[]
 for u,ev in [(0,plan(False)['events']),(1,candidate()),(1,candidate(32.6,42.7))]:
  ev=[a for a in ev if 31.2<a['t']<186.8]
  s=move(starts[u],ev,186.8,lambda d:d.rng.seed(i))
  res.append([s.t,s.kills,str(s.errors[0]['reason'])if s.errors else s.leaks[0]['id'] if s.leaks else 'ok',any(a['op']=='wall' and tuple(a['pos'])==(3,2) and a['t']<61 for a in s.stage.events),[(e['t'],e['id'])for e in s.log if e['event']=='kill' and e['id']in (6,29,19)],[(x['t'],x['name'])for x in s.log if x['event']=='death' and '@'not in x['name']]])
 return [i,res]
if __name__=='__main__':
 with Pool(12,initializer=setup5)as p,(OUT/'up5.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(run5,range(52000,52100)):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
