from own340_sim.fishtrial import *
sets=[[(267,3)],[(267,3),(280.2,2)],[(267,3),(285.6,3)],[(267,2),(282.8,3)],[(267,3),(280.2,2),(285.6,3)]]
def fish(i):
 cfg,st,seed=i
 s=board(cfg)
 ev=sorted([stone(t,x) for t,x in sets[st]]+ops(2)[1:],key=lambda a:a['t'])
 d=fork34(s,dict(v,events=s.plan['events']+ev),450,lambda y:y.rng.seed(seed))
 return [cfg,st,seed,d.t,d.victory(),d.leaks[:1],d.errors[:1],[(a['action']['t'],a['before']['dp'],a['after']['dp']) for a in d.actions if a['action']['t']>=267]]
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool:rows=pool.map(fish,[(cfg,st,i) for cfg in [(252.3,261.8,264),(252.5,261.8,264)] for st in range(5) for i in range(3000,3008)],chunksize=4)
 (OUT/'fishref.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for j in range(0,len(rows),8):
  a=rows[j:j+8]
  print(a[0][0][0],a[0][1],Counter(x[5][0]['id'] if x[5] else x[6][0]['reason'] if x[6] else 'win' for x in a),[sum(x[3]>=t for x in a) for t in (290,300,322)])
