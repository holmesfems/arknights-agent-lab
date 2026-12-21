from own340_sim.video47 import *
def before(i):
 rows=[]
 for x in [-1,2]:
  ev=[stone(267,2)] if x==2 else []
  s=fork34(z,dict(v,events=v['events']+ev),290,lambda a:a.rng.seed(i))
  for name,ops in [('ref',ref()),('swap',strat(1 if x<0 else 5))]:
   d=play(s,ops,450) if s.t>=290 and not s.leaks and not s.errors else s
   rows.append(dict(seed=i,tile=x,case=name,at290=s.t>=290,k=s.kills,win=d.victory(),t=d.t,leaks=d.leaks,errors=d.errors,waits=[a for a in d.log if a['t']>=290 and a['event'] in ('wait','skip')]))
 return rows
if __name__=='__main__':
 from multiprocessing import Pool
 from collections import Counter
 with Pool(2) as pool:rows=sum(pool.map(before,range(3000,3032)),[])
 (OUT/'before47.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 print(Counter((r['tile'],r['case'],r['at290'],r['win']) for r in rows))
