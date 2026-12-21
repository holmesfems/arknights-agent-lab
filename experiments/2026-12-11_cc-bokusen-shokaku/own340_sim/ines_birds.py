from own340_sim.ines_stone import *
from copy import deepcopy
old=fork34(base,q,235,lambda a:a.rng.seed(108565))
def birds(i,tile=None,nxt=249.5,hp=2800):
 s=move(c,[dict(a,t=247.78) if a['t']==247.99 else a for a in v['events'] if 238.6<a['t']<=247.99],247.8,lambda z:(adjust(z),z.rng.seed(i)))
 def insert(z):
  z.kills-=2
  z.stones.pop((0,3),None)
  for j,y in [(43,3.85),(44,4.5)]:
   e=deepcopy(old.enemies[j])
   e.update(pos=(1.,y),_path=e['_path'][:-2],_done=9,slow=1,slow_end=0,stone_slows=[],next=nxt,hp=hp,_scan=248.,remaining=y+10)
   z.enemies[j]=e
 ev=([stone(247.8333333,*tile)] if tile else [])+[ret(248.2,'テキサス')]
 return move(s,ev,248.5,insert)
def diag(i,tile,top,face,nxt,hp):
 s=birds(i,tile,nxt,hp)
 if s.errors or s.leaks:return dict(err=s.errors+ s.leaks)
 r=actual(s,'top' if top else 'left',face=face,sp=True,rt=254.8 if top else 255.5)
 return r
if __name__=='__main__':
 rows=[]
 for tile in [None,(0,4),(2,4)]:
  for nxt in (248.8,249.5,251,252.5):
   for hp in (2800,12000):
    s=birds(9078,tile,nxt,hp)
    for pos in [(0,3),(3,0)]:
     d=move(s,[dict(ines(face='right'),pos=list(pos)),skill(252.2,TRAG)],255.5)
     rows.append(dict(tile=tile,nxt=nxt,hp=hp,pos=pos,t=d.t,dp=d.dp,alive=INES in d.units,wang=WANG in d.units,err=d.errors,leaks=d.leaks,hits=[x['target'] for x in d.log if x['t']>248.61 and x.get('source')==INES and x['event']=='hit'],slow=[x for x in d.log if x['t']>248.6 and x['event']=='slow' and x['id'] in (43,44)]))
 (OUT/'ines_birds.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for t in [None,(0,4),(2,4)]:
  for pos in [(0,3),(3,0)]:
   a=[x for x in rows if x['pos']==pos and x['tile']==t]
   print(t,pos,[(len(x['hits']),x['alive'],x['dp'],x['wang']) for x in a])
