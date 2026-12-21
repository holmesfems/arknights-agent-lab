"""Run with -m own340_sim.ethan145 from experiment dir. Same DP/SP and tail as kal187."""
from own340_sim.stone187_raw import *
from multiprocessing import Pool
import sys
base=sim16(p0,108602,145,Stone10)
def events(lo,hi):
 return [e for e in p0['events'] if lo<e['t']<=hi]
pre=events(145,186.8)
first=events(186.8,190)
first.insert(2,stone(186.84,1,0))
mid=[dict(a,t={191.08:193.1,204.59:204.6,210:209.7}.get(a['t'],a['t'])) for a in events(190,218.9)]
tail=[dict(a,t=247.78) if a['t']==247.99 else a for a in events(238.6,248.2)]
tail.insert(1,stone(238.64,3,0))
def branch(q,t):
 d=q
 if not d.errors and not d.leaks:
  ev=[dict(a,t={223.71:223.85,225:t}.get(a['t'],a['t'])) for a in events(218.9,238.5)]
  d=move(q,sorted(ev,key=lambda a:a['t']),238.6)
 if not d.errors and not d.leaks:
  d=move(d,tail,249,lambda a:a.stock_sp.update(['テキサス',MANTRA]))
  if not d.errors and not d.leaks:d=end10(d)
 return [d.t,d.victory(),d.leaks,d.errors,[e['t'] for e in d.log if e['event']=='skill' and e.get('name')=='イーサン' and 218<e['t']<230]]
def paired(i):
 s=move(base,pre,186.8,lambda a:a.rng.seed(i))
 if not s.errors and not s.leaks:s=move(s,first,191,lambda a:setattr(a,'dp',12))
 if not s.errors and not s.leaks:s=move(s,mid[:2],193.2)
 if s.errors or s.leaks or 'ケルシー・エスペランタ' not in s.units:return [i,None,str(s.errors)[:100]]
 q=move(s,mid[2:],218.9)
 return [i,branch(q,219),branch(q,225)]
if __name__=='__main__':
 start,n=map(int,sys.argv[1:3])
 with Pool(10) as pool, (OUT/f'ethan145_{start}.jsonl').open('w',encoding='utf8') as f:
  for j,o in enumerate(pool.imap(paired,range(start,start+n))):
   print(json.dumps(o,ensure_ascii=False,default=str),file=f,flush=True)
   if j<2 or j%100==99:print(j+1,str(o)[:300],flush=True)
