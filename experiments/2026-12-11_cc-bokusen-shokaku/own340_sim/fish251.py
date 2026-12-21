from own340_sim.fishopt import *
@lru_cache(None)
def early(cfg):
 return fork34(c,setup(*cfg),251.8,adjust)
def verify(i):
 rows=[]
 for cfg,ks in [((252.2,261.8,264),[0]),((252.2,261.8,264.3),[0]),((252.3,261.8,264.3),[0])]:
  s=early(cfg)
  d=fork34(s,dict(v,events=s.plan['events']+sched(0)),298.6,lambda a:a.rng.seed(i))
  for k in ks:
   g=play(d,[a for a in sched(k) if a['t']>298.6],450) if d.t>=298.6 and not (d.errors or d.leaks) else d
   rows.append(dict(seed=i,cfg=cfg,k=k,t=g.t,kills=g.kills,win=g.victory(),leaks=g.leaks,errors=g.errors,log=[x for x in g.log if x['t']>=252 and (x['event'] in ('wait','skip','skill','flag_throw','flag_impact') or x['event']=='kill' and x['id'] in [30,51,55] or x['event']=='death' and x['name'] in g.load or x.get('target')=='トラゴーディア')]))
 return rows
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool:rows=sum(pool.map(verify,range(7000,7040),chunksize=2),[])
 (OUT/'fish251.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for j in range(3):
  a=rows[j::3]
  print(j,[sum(x['t']>=t for x in a) for t in (280,290,310,322,342)],sum(x['win'] for x in a),Counter(x['leaks'][0]['id'] if x['leaks'] else 'err' if x['errors'] else 'win' for x in a),sum(any(e['event']=='death' and e['name']=='トラゴーディア' and e['t']<280 for e in x['log']) for x in a))
