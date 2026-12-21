from own340_sim.fast47 import *
def run_case(arg):
 i,x,k=arg
 start=prep(x)
 def seq(late):
  return [a for a in ops(x,False,late) if a['t']>290]
 d=fork34(start,dict(v,events=[a for a in start.plan['events'] if a['t']<=290]+seq(False)),322.3,None if i is None else lambda z:z.rng.seed(i))
 rows=[]
 for late in (False,True):
  g=play(d,[a for a in seq(late) if a['t']>322.3],450)
  rows.append(dict(seed=i,x=x,late=late,t=g.t,win=g.victory(),kills=g.kills,leaks=g.leaks,errors=g.errors,log=[a for a in g.log if a['t']>=322 and (a['event'] in ('skill','wait','skip','retreat','deploy','death') or a.get('trigger')==BAG)]))
 return rows
if __name__=='__main__':
 from multiprocessing import Pool
 old=json.loads((OUT/'validate47.json').read_text(encoding='utf8'))
 cases=[(None,-1,1)]+[tuple(a[:3]) for a in old if a[2]!=0 and a[4]>322.3]
 with Pool(3) as pool:rows=sum(pool.map(run_case,cases,chunksize=2),[])
 (OUT/'ready47.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for x in (-1,2):
  for late in (False,True):
   rr=[r for r in rows if r['seed']!=None and r['x']==x and r['late']==late]
   print(x,late,sum(r['win'] for r in rr),sum(bool(r['errors']) for r in rr),sum(any(a.get('trigger')==BAG for a in r['log']) for r in rr))
