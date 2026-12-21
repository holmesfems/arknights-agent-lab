from own340_sim.ines249 import *
def anchor249(i):
 return move(c,[dict(a,t=247.78) if a['t']==247.99 else a for a in v['events'] if 238.6<a['t']<=248.2],248.5,lambda z:(adjust(z),z.rng.seed(i)))
def extra(i):
 s=anchor249(i)
 out=dict(i=i,types={e['id']:e['name'] for e in s.visible()},dist60=abs(3*(s.enemies[60]['pos'][0]-8)+8*s.enemies[60]['pos'][1])/8.544 if 60 in s.enemies else None)
 for f in ['up','left','down']:
  out[f]=run(s,'left',face=f)
 out['noSP']=run(s,'top')
 out['fast']=run(s,'top',rt=254.8,sp=True)
 out['direct']=run(s,'top',sp=True,mode=1)
 return out
if __name__=='__main__':
 from multiprocessing import Pool
 ids=[a['i'] for a in json.loads((OUT/'ines249.json').read_text(encoding='utf8')) if 'top' in a]
 with Pool(3) as pool:
  rows=[]
  for r in pool.imap(extra,ids,chunksize=2):
   rows.append(r)
   if len(rows)%10==0:(OUT/'ines_more.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 (OUT/'ines_more.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
