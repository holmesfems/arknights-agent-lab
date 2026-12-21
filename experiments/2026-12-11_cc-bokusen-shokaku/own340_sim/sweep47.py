from own340_sim.finish1704 import *
def test(k):
 seed,t,deploy=k
 ev=first(t=deploy)+finish(t,341.9,True)[3:]
 d=check(ev,seed)
 return [seed,t,deploy,d.victory(),d.t,d.kills,d.leaks[:1],d.errors[:1]]
if __name__=='__main__':
 from multiprocessing import Pool
 from collections import Counter
 with Pool(3) as pool:
  rows=pool.map(test,[(i,322.3,t) for i in [None,*range(1000,1020)] for t in (295,299,302)])
 print(Counter((a[2],a[3],a[4]>=330) for a in rows))
 print([a[:6] for a in rows if a[3]])
 (OUT/'sweep47.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
