import own340_sim.stone10 as src
from own340_sim.stone10 import *
from multiprocessing import Pool
class Flat(Stone10):
 def pay(self,price,a):
  if self.t>=238 and a.get('value')=='Stone':return self.dp-price
  return super().pay(price,a)
def alt(i):
 s=early(i,False)
 result={}
 if s.leaks or s.errors:return result
 for k,tiles in [('A1b',(2,)),('A1c',(3,)),('flat2',(1,3)),('flat3',(1,3,1)),('flatB',(2,3,1))]:
  if k.startswith('flat'):s.__class__=Flat
  result[k]=report(end10(start10(s,tiles)))
 return result
if __name__=='__main__':
 with Pool(6,initializer=init) as pool:
  results={}
  for i,r in enumerate(pool.imap(alt,range(108524,108624)),108524):
   if r:results[i]=r
   if i%10==3:(OUT/'stone10_alt.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
