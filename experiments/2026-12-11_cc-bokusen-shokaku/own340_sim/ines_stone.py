from own340_sim.ines_more import *
def pre(i,tile=None):
 ev=[dict(a,t=247.78) if a['t']==247.99 else a for a in v['events'] if 238.6<a['t']<=248.2]
 if tile:ev.append(stone(247.8333333,*tile))
 return move(c,sorted(ev,key=lambda a:a['t']),248.5,lambda z:(adjust(z),z.rng.seed(i)))
def actual(s,key,face='right',mode=0,asc=264,sp=False,rt=255.5,tt=252.2):
 ev=[]
 if key=='base':ev=[m(251.8),skill(tt,TRAG)]
 else:
  pos=(0,3) if key=='left' else (3,0)
  if pos in s.stones:ev.append(remove())
  ev.extend([dict(ines(face=face),pos=list(pos)),skill(tt,TRAG),ret(rt,INES)])
  if key!='left':ev.append(m(round(rt+.1,4)))
 ev+=late(mode,asc,tt)
 def change(a):
  a.dp=s.dp
  if sp:a.stock_sp.add(MANTRA)
 d=move(s,sorted(ev,key=lambda e:e['t']),256.7 if key=='left' else 450,change)
 hits=[(x['t'],x['target']) for x in d.log if 248.5<x['t']<256 and x['event']=='hit' and x.get('source')==INES]
 return dict(t=d.t,k=d.kills,win=d.victory(),err=d.errors[:1],leak=d.leaks[:1],dp=d.dp,hits=hits,ready=d.ready[INES],ops=[(x['action']['t'],x['before']['dp'],x['after']['dp']) for x in d.actions if x['action']['t']>=248.5],events=[(x['t'],x['event'],x.get('name'),x.get('sp')) for x in d.log if x['t']>248.5 and x['event'] in ('skill','deploy','wait','death','skip') and x.get('name') in d.load])

def study(i):
 a=pre(i)
 s=pre(i,(0,4))
 return dict(i=i,normal=actual(a,'top',sp=True,rt=253.8),stone=actual(s,'top',sp=True,rt=254.8),boost=actual(a,'top',sp=True,rt=254.8,asc=264.3,tt=252.3))
if __name__=='__main__':
 from multiprocessing import Pool
 ids=[a['i'] for a in json.loads((OUT/'ines249.json').read_text(encoding='utf8')) if 'top' in a]
 with Pool(3) as pool:
  rows=pool.map(study,ids,chunksize=2)
 (OUT/'ines_stone.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
