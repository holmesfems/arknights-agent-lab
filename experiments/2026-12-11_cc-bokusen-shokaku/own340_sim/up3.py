from own340_sim.upsearch import *
def init3():
 global z3
 z3=sim16(P,108602,32.8,Video2)
def fix3(key):
 st,loc,face,ti,j,b,c=key
 ev=edits((0,[],loc,face,ti,st))
 a=[]
 for e in ev:
  t=e['t']
  if t==41.01 and j:
   e=stone(j,7,3)
  if t==42.9 and j:continue
  if t==45.26 and b:
   e=stone(max(45.26,j+4.1),*b)
  if c and t==36.6:e=stone(t,*c)
  if j and t in (49.44,53.63,57.82):e=dict(e,t=max(t,j+{49.44:8.2,53.63:12.3,57.82:16.4}[t]))
  a.append(e)
 return sorted(a,key=lambda e:e['t'])
def test3(key):
 es=fix3(key)
 s=move(z3,[e for e in es if 32.8<e['t']<57.82],57.8)
 if s.errors or s.leaks:return [key,s.t,str(s.errors or s.leaks)[:50]]
 pos=[round(x,2) for x in s.enemies.get(6,{}).get('pos',[])]
 keep=(4,3)not in s.reserved()
 b=move(s,[e for e in es if s.t<e['t']<=61 and (keep or e.get('pos')!=[4,3])],61)
 if not (3,2) in b.stage.ridges or b.errors or b.leaks:return [key,b.t,'no',pos]
 d=move(b,[e for e in es if b.t<e['t']<=145],145)
 return [key,d.t,'hill',pos,d.kills,d.dp,str(d.errors or d.leaks)[:108],[(a['t'],a['name'])for a in d.log if a['event']=='death' and '@'not in a['name']],keep]
if __name__=='__main__':
 keys=[(st,[7,4],'left',32.96,j,b,c)for st in [33,34,34.84,35.3,36.1,37,38,39,40,41,42]for j,b in [(0,[]),(0,[7,3]),(42,[8,2]),(43,[8,2]),(43.7,[8,2]),(44.4,[8,2])]for c in [[],[8,0],[7,0],[7,3],[7,5],[7,1]]]
 with Pool(12,initializer=init3)as p,(OUT/'up3.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(test3,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
