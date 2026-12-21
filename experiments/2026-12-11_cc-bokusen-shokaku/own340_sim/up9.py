from own340_sim.up8 import *
def build9(k=(129.83,134.8,133.81,134.9),t=33.2,j=42.7,t2=103.3,tile=None):
 p=newplan(t,j,t2,tile=tile)
 return dict(p,events=[e for e in p['events'] if e['t']<=129]+late8(k)+[e for e in p['events']if e['t']>=186.8])
def setup9():
 global z9
 z9=[sim16(plan(u),108602,31.2,Video2)for u in [False,True]]
def test9(i):
 out=[]
 for u,p in [(0,plan(False)),(1,build9()),(1,build9(t=32.6))]:
  s=move(z9[u],[e for e in p['events'] if 31.2<e['t']<141.5],141.4,lambda a:a.rng.seed(i))
  kill=next((e['t']for e in s.log if e['event']=='kill' and e['id']==29),None)
  if not s.errors and not s.leaks and kill:
   s=move(s,[e for e in p['events']if 141.4<e['t']<238.6],238.6)
  out.append([s.t,s.kills,s.dp,kill,any(a['op']=='wall' and tuple(a['pos'])==(3,2) and a['t']<61 for a in s.stage.events),str(s.errors[0]['reason']) if s.errors else s.leaks[0]['id'] if s.leaks else 'ok',[(e['t'],e['name'])for e in s.log if e['event']=='death' and '@'not in e['name']]])
 return [i,out]
if __name__=='__main__':
 with Pool(12,initializer=setup9)as p,(OUT/'up9.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(test9,range(53000,53100)):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
