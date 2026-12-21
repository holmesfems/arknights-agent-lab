"""Paired test from the observed 23-kill checkpoint. Run from experiment directory."""
from own340_sim.ethan145 import *
start141=sim16(p0,108602,141.4,Stone10)
assert start141.kills==23 and not start141.errors
def trial141(key):
 i,x=key
 ev=([stone(141.7,8,0)] if x else [])+[dict(a,t=141.74) if a['t']==141.5 else a for a in events(141.4,163.8)]
 s=move(start141,ev,163.8,lambda a:a.rng.seed(i))
 meta={'slow':[[a['t'],a['id']] for a in s.log if a['event']=='slow' and a['t']>141.4],
 'pos':{k:e['pos'] for k,e in s.enemies.items() if k in (19,60,26,28,31,66)},'dp':s.dp}
 if not s.errors and not s.leaks:s=move(s,events(163.8,186.8),186.8)
 meta['dp186']=s.dp
 if not s.errors and not s.leaks:s=move(s,first,191,lambda a:setattr(a,'dp',12))
 if not s.errors and not s.leaks:s=move(s,mid[:2],193.2)
 if s.errors or s.leaks or 'ケルシー・エスペランタ' not in s.units:return [i,x,meta,None,str((s.t,s.errors,s.leaks))[:200]]
 meta['fish']=s.enemies.get(60,{}).get('pos')
 q=move(s,mid[2:],218.9)
 return [i,x,meta,branch(q,219),branch(q,225)]
if __name__=='__main__':
 n=int(sys.argv[1])
 with Pool(14) as pool,(OUT/'stone80_141.jsonl').open('w',encoding='utf8') as f:
  for j,o in enumerate(pool.imap(trial141,((i,x) for i in range(30000,30000+n) for x in (0,1)))):
   print(json.dumps(o,ensure_ascii=False,default=str),file=f,flush=True)
   if j<2 or j%200==199:print(j+1,str(o)[:140],flush=True)
