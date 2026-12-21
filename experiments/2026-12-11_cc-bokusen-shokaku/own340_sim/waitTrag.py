from own340_sim.fish251 import *
def wait_test(i):
 cfg=(262,261.8,264.3)
 s=early(cfg)
 seq=setup(*cfg)['events']+[dict(a,t=332.2) if a['t']==322.3 else a for a in sched(0)]
 d=fork34(s,dict(v,events=seq),261.9,lambda a:a.rng.seed(i))
 rows=[]
 for asc in (264.3,262.1):
  g=d if d.errors or d.leaks else play(d,[dict(a,t=asc) if a['t']==264.3 else a for a in seq if a['t']>261.9],450)
  rows.append(dict(seed=i,asc=asc,t=g.t,kills=g.kills,win=g.victory(),leaks=g.leaks,errors=g.errors,log=[a for a in g.log if a['t']>251 and a['event'] in ('skill','wait','skip')]))
 return rows
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool:rows=sum(pool.map(wait_test,range(7000,7040),chunksize=2),[])
 (OUT/'waitTrag.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for j in range(2):
  a=rows[j::2]
  print(j,[sum(x['t']>=t for x in a) for t in (261.8,262,264.3,280,290,310,322,342)],sum(x['win'] for x in a),Counter(x['leaks'][0]['id'] if x['leaks'] else 'err' if x['errors'] else 'win' for x in a))
