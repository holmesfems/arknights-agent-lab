from own340_sim.ines_stone import *
def route(s,t,rt,key):
 if s.leaks or s.errors:return dict(t=s.t,err=s.errors,leak=s.leaks)
 def bonus(a):a.stock_sp.add(MANTRA)
 ev=[dep(t,INES,(3,0)),skill(252.3,TRAG),ret(rt,INES),m(round(rt+.1,2))] if key else [m(251.8),skill(252.3,TRAG)]
 d=move(s,ev+late(0,264.3),450,bonus)
 return dict(t=d.t,win=d.victory(),err=d.errors,leak=d.leaks,k=d.kills,slow=[x['t'] for x in d.log if x['t']>248 and x['event']=='slow' and x.get('id')==60],stones=[(x['t'],x['pos']) for x in d.log if x['t']>248 and x['event']=='stone'],ops=[(x['action']['t'],x['before']['dp'],x['after']['dp']) for x in d.actions if x['action']['t']>=248.5],events=[(x['t'],x['event'],x.get('name')) for x in d.log if x['t']>=248.5 and x['event'] in ('wait','skip','deploy','skill','death') and x.get('name') in d.load])
def scan(i):
 rows=dict(i=i)
 for x in [1,3,2]:
  s=pre(i,(x,0))
  rows[str(x)]=route(s,248.6 if x==1 else 249.4,254.8 if x==1 else 255.5,True)
  if x==3:rows['stoneOnly']=route(s,0,0,False)
 return rows
if __name__=='__main__':
 from multiprocessing import Pool
 ids=[a['i'] for a in json.loads((OUT/'ines249.json').read_text(encoding='utf8')) if 'top' in a]
 with Pool(3) as pool:
  rows=[]
  for r in pool.imap(scan,ids,chunksize=2):
   rows.append(r)
   if len(rows)%10==0:(OUT/'ines_upper.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 (OUT/'ines_upper.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
