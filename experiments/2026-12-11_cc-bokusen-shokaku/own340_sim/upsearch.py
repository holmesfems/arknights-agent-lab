from own340_sim.upbeac import *
def init2():
 global z
 z=sim16(P,108602,29.8,Video2)
def edits(key):
 i,xy,loc,face,ti,st=key
 a=[]
 for e in P['events']:
  t=e['t']
  if t==i:e=stone(t,*xy)
  if t==42.9 and i==41.01:continue
  if t==32.96:e=dict(e,t=ti,pos=loc,facing=face)
  if t==34.84:e=dict(e,t=st)
  a.append(e)
 return sorted(a,key=lambda e:e['t'])
def check(s,ev,k,limit=145):
 if s.errors or s.leaks:return [k,s.t,'start']
 a=move(s,[e for e in ev if s.t<e['t']<57.82],57.8)
 if a.errors or a.leaks:return [k,a.t,str(a.errors or a.leaks)[:55]]
 heavy=a.enemies.get(6,{})
 pos=tuple(round(v,2)for v in heavy.get('pos',()))
 keep=(4,3)not in a.reserved()
 b=move(a,[e for e in ev if a.t<e['t']<=61 and (keep or e['t']!=57.82)],61)
 if not (3,2) in b.stage.ridges or b.errors or b.leaks:return [k,b.t,'no',pos]
 d=move(b,[e for e in ev if b.t<e['t']<=limit],limit)
 return [k,d.t,'hill',pos,d.kills,d.dp,str(d.errors or d.leaks)[:110],[(a['t'],a['name'])for a in d.log if a['event']=='death' and '@'not in a['name']],keep]
def go(key):return check(z,edits(key),key)
if __name__=='__main__':
 keys=[]
 for t in (32.96,34.5,36.8,38.5):
  for loc,f in [([7,4],'left'),([7,4],'up'),([7,3],'left'),([7,5],'left'),([7,3],'down')]:
   for i,xy in [(0,[])]+[(i,xy)for i in (29.88,36.6,41.01,45.26)for xy in [[7,3],[7,4],[7,5],[8,3],[4,3]]]:
    keys.append((i,xy,loc,f,t,34.84))
 with Pool(12,initializer=init2)as p,(OUT/'upsearch.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(go,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
