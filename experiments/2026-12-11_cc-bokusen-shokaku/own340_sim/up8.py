from own340_sim.up5 import *
def newplan(t=33.2,j=42.7,t2=103.3,skip=(),tile=None):
 a=[]
 for e in candidate(t,j):
  if e['t']==111.54:e=dict(e,t=t2)
  if e['t']==118.63:
   if tile is None:continue
   e=stone(118.63,*tile)
  if e['t'] in skip:continue
  a.append(e)
 return dict(P,events=sorted(a,key=lambda e:e['t']))
def setup8():
 global z
 z=sim16(newplan(),108602,129,Video2)
def late8(k):
 t,u,m,asc=k
 repl={129.97:t,134.37:u,133.81:m,134.48:asc}
 return sorted([dict(a,t=repl.get(a['t'],a['t']))for a in candidate() if 129<a['t']<186.8],key=lambda a:a['t'])
def run8(k):
 d=move(z,late8(k),151)
 return [k,d.t,d.kills,d.dp,str(d.errors or d.leaks)[:75],d.enemies.get(29,{}).get('hp'),[(a['t'],a['pos'])for a in d.stage.events if a['op']=='write' and a.get('id')==29]]
if __name__=='__main__':
 keys=[(t,u,m,u+.1) for t in [129.8,129.83,129.86,129.89,129.92,129.94,129.97,130,130.1,130.3,130.6,131]for u in [133.95,134.1,134.2,134.32,134.37,134.5,134.8,135.1,135.4,135.7]for m in [133.76,133.9,134.1]if u>=t+4 and u>m]
 with Pool(10,initializer=setup8)as p,(OUT/'up8.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(run8,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
