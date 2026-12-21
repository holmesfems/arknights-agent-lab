from own340_sim.up3 import *
def setup4():
 global z
 z=sim16(P,108602,31.2,Video2)
def ev4(k):
 st,j,skip=k
 ev=[]
 for e in P['events']:
  t=e['t']
  if t==34.84:e=dict(e,t=st)
  if t==41.01:e=stone(j,7,3)
  if t==42.9 or t==skip:continue
  if t in (45.26,49.44,53.63,57.82):
   idx=[u for u in (45.26,49.44,53.63,57.82)if u<=t and u!=skip]
   e=dict(e,t=round(max(t,j+len(idx)*4.12),3))
  ev.append(e)
 return sorted(ev,key=lambda a:a['t'])
def go4(k):return check(z,ev4(k),k)
if __name__=='__main__':
 keys=[(st,j,skip)for st in [31.4,31.8,32.2,32.6,32.85,33,33.1,33.2,33.3,33.4,33.5,33.6,33.8,34,34.4]for j in [42,42.4,42.7,43,43.3,43.6,44,44.5,45] for skip in [45.26,49.44,53.63,57.82]]
 with Pool(12,initializer=setup4)as p,(OUT/'up4.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(go4,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
