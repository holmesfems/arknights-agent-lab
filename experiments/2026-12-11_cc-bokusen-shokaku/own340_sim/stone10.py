from own340_sim.replay340 import *
from own340_sim.ines_upper import *
from v2_sim import BAG
from math import dist
class Stone10(Passed29):
 def device(self,a):
  q=tuple(a['pos']) if 'pos' in a else ()
  if self.t>=204 and a.get('value')=='Stone':
   reason=('occupied' if q in self.reserved() else 'enemy' if any(not e['air'] and dist(e['pos'],q)<=self.cfg['stone_occupancy'] for e in self.visible()) else 'cd' if self.t-self.last_stone<3.9999 else 'stock' if not self.stock else 'dp' if self.dp < -3 else '')
   self.record('try10',pos=q,why=reason,dp=self.dp)
   if reason:return
  if a.get('value')=='RemoveStone' and self.t>249:
   if q not in self.stones:return
   self.record('remove10',pos=q)
  return super().device(a)
def init():
 global z
 z=sim16(dict(v,events=[a for a in v['events'] if a['t']!=141.39]),108602,204.5,Stone10)
def early(i,b):
 ev=[]
 for a in v['events']:
  t=a['t']
  if not 204.5<t<=238.5:continue
  if t in (204.59,210):a=stone(204.6 if t<205 else 209.7, (1 if t<205 else 3) if b else 9,0 if b else 3)
  if t==223.71:a=dict(a,t=223.85)
  ev.append(a)
 return move(z,ev,238.6,lambda a:a.rng.seed(i))
def start10(s,tiles):
 ev=[dict(a,t=247.78) if a['t']==247.99 else a for a in v['events'] if 238.6<a['t']<=248.2]
 for t,x in zip((238.64,242.8,248.6),tiles):
  if x:ev.insert(1,stone(t,x,0))
 def fix(a):
  a.dp=18
  a.stock_sp.add('テキサス')
  a.stock_sp.add(MANTRA)
 return move(s,sorted(ev,key=lambda a:a['t']),249,fix)
def end10(s):
 ev=[dict(remove(249.17),pos=[3,0]),dep(249.2,INES,(3,0)),skill(252.3,TRAG),ret(255.5,INES),m(255.6),skill(261.8,MANTRA),skill(264.3,ASC),ethan(280),ret(291.5),dep(301,SAIL,(3,0)),skill(312.5,SAIL),ret(320.8,SAIL),dep(321,INES,(3,0))]+[e for e in late() if e['t']>320]+[ret(342.1,INES),dict(dep(342.9,BAG,(7,1)),facing='up')]
 for t in [264.5,290,450]:
  if s.errors or s.leaks or s.victory():break
  s=move(s,[x for x in ev if x['t']>s.t],t)
 return s
def report(d):
 return dict(t=d.t,k=d.kills,win=d.victory(),err=d.errors,leak=d.leaks,ops=[(x['action']['t'],x['before']['dp'],x['after']['dp'])for x in d.actions if 238<=x['action']['t']<=265],stones=[(x['t'],x['pos'],x.get('why'))for x in d.log if x['t']>=204 and x['event'] in ('try10','remove10')],dead=[(x['t'],x['name'])for x in d.log if x['t']>=204 and x['event']=='death' and '@' not in x['name']],frames={str(x['t']):[x['kills'],x['dp'],x['stones'],{i:[e['pos'],round(e['hp'])] for i,e in x['enemies'].items() if e['name'] in ('旺財','挟潮・来') or int(i) in (30,60,19,42,43,44)}] for x in d.frames if 238<=x['t']<=290},slow=[(x['t'],x['id'])for x in d.log if x['t']>204 and x['event']=='slow' and x['id'] in [41,54,55,30,60]])

def trial(i):
 r={}
 for b in (False,True):
  s=early(i,b)
  for k,tiles in ([('B',())] if b else [('base',()),('A1',(1,)),('A2',(1,3)),('A3',(1,3,1))]):
   d=s
   if not s.errors and not s.leaks:d=end10(start10(s,tiles))
   r[k]=report(d)
 return r
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(6,initializer=init) as pool:
  results={}
  for i,r in enumerate(pool.imap(trial,range(108524,108624)),108524):
   results[i]=r
   if len(results)%5==0:(OUT/'stone10.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
