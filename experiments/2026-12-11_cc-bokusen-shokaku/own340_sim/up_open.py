from own340_sim.stone187_raw import *
from v2_sim import Video2
def plan(up=True):
 return dict(p0,events=[dict(a,facing='up') if up and a.get('name')==TRAG and a['op']=='deploy' else a for a in p0['events']])
from multiprocessing import Pool
import sys
P=plan()
def initup():
 global z
 z=sim16(P,108602,34.7,Video2)
def sched(key):
 t,x,y,i,c=key
 es=[]
 for a in P['events']:
  if not 34.7<a['t']<145:continue
  if a['t']==34.84:a=dict(a,t=t)
  if a['t']==57.82 and i!=57.82:continue
  if a['t']==i:a=stone(i,x,y)
  if a['t']==63.18:a=dict(a,pos=c[:2],facing=c[2])
  es.append(a)
 return sorted(es,key=lambda e:e['t'])
def test(key):
 d=move(z,sched(key),145)
 return [key,d.t,d.kills,d.dp,str(d.errors[0]['reason']) if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',round(d.leaks[0]['hp']) if d.leaks else 0,[(a['t'],a['name']) for a in d.log if a['t']>34 and a['event']=='death' and '@' not in a['name']],[(a['t'],a['pos'])for a in d.log if a.get('id')==6 and a['event']=='burst']]
C=[8,0,'left']
if __name__=='__main__':
 keys=[]
 for t in [34.84,35.5,36.5,37.5,38.5,39.5,40.5,42,44,46]:
  keys.append((t,0,0,0,C))
  for i in (45.26,49.44,53.63,57.82):
   for x,y in [(4,3),(4,2),(3,3),(6,3),(7,3),(6,4),(5,2),(4,0),(4,1)]:
    keys.append((t,x,y,i,C))
  for c in [[4,0,'down'],[4,3,'up'],[3,0,'right'],[6,3,'up'],[7,0,'left'],[4,2,'up']]:
   keys.append((t,0,0,0,c))
 with Pool(12,initializer=initup) as p,(OUT/'up_open.jsonl').open('w',encoding='utf8') as f:
  for a in p.imap(test,keys):print(json.dumps(a,ensure_ascii=False),file=f,flush=True)
