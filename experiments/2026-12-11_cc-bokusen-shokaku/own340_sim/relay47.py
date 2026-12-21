from own340_sim.finish1704 import *
def combo(t=299,delay=.5,flag=318,eth=290.1,trag=322.3,man=341.9):
 return [ethan(eth),ret(291.5),dep(t,'イネス',(3,0)),ret(t+delay,'イネス'),dep(t+delay+.3,'サイラッハ',(3,0)),skill(flag,'サイラッハ')]+finish(trag,man,True)[3:]
def reverse(t=298.7,flag=311.8,sw=317):
 return [ethan(290.1),ret(291.5),dep(t,'サイラッハ',(3,0)),skill(flag,'サイラッハ'),ret(sw,'サイラッハ'),dep(sw+.25,'イネス',(3,0))]+finish(322.3,341.9,True)[3:]
def relay(t=299,delay=4,flag=317,tex=332.4):
 ev=combo(t,delay,flag)
 return sorted(ev+[ret(tex-.3,'サイラッハ'),dep(tex,'テキサス',(3,0)),skill(tex+2.3,'テキサス')],key=lambda a:a['t'])
def test(arg):
 i,key=arg
 ev=choices()[key]
 d=check(ev,i)
 return [i,key,d.victory(),d.t,d.kills,d.leaks[:1],d.errors[:1],[(x['t'],x['event'],x['name']) for x in d.log if x['t']>=290 and x['event'] in ('wait','skip')]]
def choices():
 return [combo(299,4,317),relay(),relay(298,4,315.5),relay(300,4,317.5),relay(301,3,317.5)]
def batch(start,n,keys,name):
 from multiprocessing import Pool
 from collections import Counter
 with Pool(3) as pool:
  rows=pool.map(test,[(i,k) for i in range(start,start+n) for k in keys],chunksize=2)
 (OUT/(name+'.json')).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for k in keys:
  xs=[x for x in rows if x[1]==k]
  print(k,Counter('win' if x[2] else 'early' if x[3]<315 else 'late' if x[3]<330 else 'end' for x in xs),sum(bool(x[6]) for x in xs),sum(bool(x[7]) for x in xs))
if __name__=='__main__':batch(1000,16,range(len(choices())),'relay47')
