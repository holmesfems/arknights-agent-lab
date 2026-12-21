from own340_sim.up5 import *
def setup7():
 global z
 z=sim16(dict(P,events=candidate()),108602,103,Video2)
def run7(k):
 t,a,b=k
 ev=[]
 for e in candidate():
  u=e['t']
  if not 103<u<186.8:continue
  if u==111.54:e=dict(e,t=t)
  if u==114.43:e=stone(u,*a)
  if u==118.63:
   if not b:continue
   e=stone(u,*b)
  ev.append(e)
 d=move(z,sorted(ev,key=lambda e:e['t']),186.8)
 return [k,d.t,d.kills,d.dp,str(d.errors[0]['reason']) if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',[(x['t'],x['id']) for x in d.log if x['event']=='kill' and x['id']in(19,29,60)],[(x['t'],x['name']) for x in d.log if x['event']=='death' and '@'not in x['name']]]
if __name__=='__main__':
 keys=[(t,a,b)for t in [103.3,105,107,108,109,110,110.5,111,111.54,112,113,114]for a in [[0,2],[3,0],[7,1],[4,1]]for b in [[],[7,1],[7,2],[3,0],[2,0],[4,1],[1,0],[4,3],[0,2]]if a!=b]
 with Pool(12,initializer=setup7)as p,(OUT/'up7.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(run7,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
