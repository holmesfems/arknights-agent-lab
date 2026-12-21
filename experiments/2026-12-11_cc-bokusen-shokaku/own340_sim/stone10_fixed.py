from own340_sim.stone10_alt import *
def setup():
 global q
 init()
 q=early(108530,False)
def fixed(i):
 q.rng.seed(i)
 x=q.enemies[41]
 x.update(pos=(.35,0.),remaining=4.65)
 r={}
 for k,tiles in [('base',()),('A1',(1,)),('A1c',(3,)),('A2',(1,3)),('A3',(1,3,1))]:
  q.__class__=Flat if k in ('A2','A3') else Stone10
  d=end10(start10(q,tiles))
  r[k]=report(d)
 return r
if __name__=='__main__':
 with Pool(6,initializer=setup) as pool:
  results={}
  for i,r in enumerate(pool.imap(fixed,range(19000,19040)),19000):
   results[i]=r
   if len(results)%5==0:(OUT/'stone10_fixed.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
