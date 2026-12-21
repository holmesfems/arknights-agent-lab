"""Offline matched comparison. Reseed only before Ethan's second cast."""
from own340_sim.fishopt import *
def plan_for(t):
 p=setup(252.3,261.8,264.3)
 ev=[dict(a,t=round(t+a['t']-225,2)) if a.get('name')=='イーサン' and a['t']>=225 else a for a in p['events']+sched(0)]
 return dict(p,events=sorted(ev,key=lambda a:a['t']))
prefix=plan_for(225)
anchor218=fork34(base,prefix,218.8,lambda z:z.rng.seed(108565))
assert anchor218.t==218.8
def replay(s,i,t):
 p=plan_for(t)
 a=fork34(s,p,238.6,lambda z:z.rng.seed(i))
 d=fork34(a,p,450,adjust) if a.t>=238.6 and not (a.errors or a.leaks) else a
 kills={x['id']:x['t'] for x in d.log if x['event']=='kill'}
 return dict(seed=i,cast=t,t=d.t,k=d.kills,win=d.victory(),bird=all(kills.get(j,999)<=238.6 for j in [42,43,44]),pre=a.kills,dp=a.dp,refund=any(x['event']=='retreat' and x['t']>248 and x.get('name')=='テキサス' for x in d.log),fish=kills.get(30),leak=d.leaks[:1],err=d.errors[:1],skills=[x['t'] for x in d.log if x['event']=='skill' and x['name']=='イーサン'],issues=[(x['t'],x['event'],x.get('name')) for x in d.log if x['t']>=218 and (x['event'] in ('skip','wait') or x['event']=='death' and x['name'] in d.load)])
def pair(i):
 return [replay(anchor218,i,t) for t in (218.9,225)]
def stats(rows):
 for t in (218.9,225):
  a=[x for x in rows if x['cast']==t]
  print(t,len(a),sum(x['bird'] for x in a),sum(x['refund'] for x in a),[sum(x['t']>=k for x in a) for k in [238.6,251.8,264.1,280,290,322,342]],sum(bool(x['fish']) for x in a),sum(x['win'] for x in a),Counter(x['leak'][0]['id'] if x['leak'] else 'err' if x['err'] else 'win' for x in a),flush=True)
def batch(fn,ids,name):
 from multiprocessing import Pool
 with Pool(3) as pool:
  rows=[]
  for row in pool.imap(fn,ids,chunksize=2):
   rows.extend(row)
   if len(rows)%50==0:
    stats(rows)
    (OUT/name).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 (OUT/name).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 stats(rows)
if __name__=='__main__':batch(pair,range(8000,8100),'ethan_compare.json')
