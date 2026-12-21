from own340_sim.fishopt import *
from v2_sim import INES,MANTRA,TRAG,ASC,WANG,SAIL
def move(s,events,end,fix=None):
 return fork34(s,dict(v,events=[a for a in s.plan['events'] if a['t']<=s.t]+events),end,fix)
def texas(d):
 return move(d,[dict(a,t=247.78) if a['t']==247.99 else a for a in v['events'] if 238.6<a['t']<=248.2],248.5,adjust)
def remove(t=248.5333333):return dict(t=t,op='device',value='RemoveStone',pos=[0,3])
def ines(t=248.6,face='up'):return dict(dep(t,INES,(0,3)),facing=face)

from collections import Counter
def late(mode=0,asc=264,trag=252.2):
 tail=[skill(261.8,MANTRA),skill(asc,ASC),ethan(280),ret(291.5),dep(301,INES,(3,0)),ret(304,INES),dep(304.3,SAIL,(3,0)),skill(317.5,SAIL),skill(322.3,TRAG),skill(322.4,ASC),ethan(335),skill(341.9,MANTRA)]
 if mode==1:tail=[a for a in tail if a.get('name')!=INES]
 return tail
def m(t):return dict(dep(t,MANTRA,(4,1)),facing="right")
def run(s,key,face='right',mode=0,asc=264,sp=False,rt=255.5,tt=252.2):
 ev=[]
 if key=='base':ev=[m(251.8),skill(tt,TRAG)]
 else:
  pos=(0,3) if key=='left' else (3,0)
  if pos in s.stones:ev.append(remove())
  ev.extend([dict(ines(face=face),pos=list(pos)),skill(tt,TRAG),ret(rt,INES)])
  if key!='left':ev.append(m(round(rt+.1,4)))
 ev+=late(mode,asc,tt)
 def change(a):
  a.dp=24
  if sp:a.stock_sp.add(MANTRA)
 d=move(s,sorted(ev,key=lambda e:e['t']),256.7 if key=='left' else 450,change)
 hits=[(x['t'],x['target']) for x in d.log if 248.5<x['t']<256 and x['event']=='hit' and x.get('source')==INES]
 return dict(t=d.t,k=d.kills,win=d.victory(),err=d.errors[:1],leak=d.leaks[:1],dp=d.dp,hits=hits,ready=d.ready[INES],ops=[(x['action']['t'],x['before']['dp'],x['after']['dp']) for x in d.actions if x['action']['t']>=248.5],events=[(x['t'],x['event'],x.get('name'),x.get('sp')) for x in d.log if x['t']>248.5 and x['event'] in ('skill','deploy','wait','death','skip') and x.get('name') in d.load])
def sample(i):
 s=move(c,[dict(a,t=247.78) if a['t']==247.99 else a for a in v['events'] if 238.6<a['t']<=248.2],248.5,lambda z:(adjust(z),z.rng.seed(i)))
 if s.t<248.5 or s.dp!=22:return dict(i=i,t=s.t,dp=s.dp)
 return dict(i=i,stone=(0,3) in s.stones,fish=s.enemies.get(60,{}).get('pos'),base=run(s,'base'),left=run(s,'left'),top=run(s,'top',sp=True))
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool:
  rows=[]
  for r in pool.imap(sample,range(9000,9100),chunksize=2):
   rows.append(r)
   if len(rows)%20==0:(OUT/'ines249.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 print(len([r for r in rows if 'top' in r]))
