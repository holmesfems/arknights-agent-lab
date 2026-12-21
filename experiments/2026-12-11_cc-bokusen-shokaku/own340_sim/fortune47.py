from own340_sim.fast47 import *
def compare(r):
 i=r['seed']
 x=r['x']
 if r.get('fast'):
  start=z
  seq=ops(2)
 else:
  start=prep(x)
  seq=[a for a in ops(x,False,True) if a['t']>290]
 d=fork34(start,dict(v,events=[a for a in start.plan['events'] if a['t']<=start.t]+seq),342.8,None if i is None else lambda y:y.rng.seed(i))
 assert d.t==342.8 and not d.errors
 results=[]
 for pos,facing in [((7,1),'up'),((6,0),'left'),((7,0),'left'),((6,0),'right')]:
  cage=d.cage_name(pos) in d.units
  ev=([dict(t=342.9,op='device',value='ReleaseCage',pos=list(pos))] if cage else [])+[dict(dep(343.1,BAG,pos),facing=facing)]+[a for a in seq if a['t']>343.1]
  g=play(d,ev,450)
  hits=[a for a in g.log if a['t']>342.8 and a.get('trigger')==BAG]
  results.append(dict(seed=i,fast=r.get('fast',False),x=x,pos=pos,facing=facing,cage=cage,glyph=d.stage.glyphs.get(pos),t=g.t,win=g.victory(),kills=g.kills,errors=g.errors,leaks=g.leaks,attacks=g.stats[BAG]['attacks']-d.stats[BAG]['attacks'],death=[a['t'] for a in g.log if a['t']>342.8 and a['event']=='death' and a['name']==BAG],proc=len(set(a['t'] for a in hits)),added=sum(a['count']-a['excess'] for a in hits if a['id']<57),wait=[a for a in g.log if a['t']>342.8 and a['event'] in ('wait','skip')]))
 return results
if __name__=='__main__':
 from multiprocessing import Pool
 old=json.loads((OUT/'ready47.json').read_text(encoding='utf8'))
 cases=[a for a in old if a['late'] and a['t']>342.8]
 cases.extend(dict(seed=i,x=2,fast=True) for i in (3015,3024))
 with Pool(3) as pool:rows=sum(pool.map(compare,cases,chunksize=2),[])
 (OUT/'fortune47.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 print(len(cases))
