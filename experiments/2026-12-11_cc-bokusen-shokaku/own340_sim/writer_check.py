from own340_sim.writer_timing import *
import random
def init3():
 global b
 b=sim16(p,108602,125,ObservedLane)
def compare(i):
 rng=random.Random(i)
 a=rng.choice
 s14=a([125.69,125.76,125.79])
 s15=a([129.87,129.94,129.97,130])
 s16=a([134.32,134.39,134.45])
 tm=a([133.63,133.7,133.77,133.81])
 ac=round(s16+a([.05,.11]),2)
 ti=a([136.3,136.33,136.37])
 tx=a([140.25,140.3,140.36])
 t=a([131.75,131.8,131.85,131.9,131.95])
 out=dict(i=i,times=[s14,s15,s16,tm,ac,ti,tx,t])
 for k,when in [('old',s15),('late',t),('omit',s15)]:
  ch={50:dict(t=s14),51:dict(t=when),52:dict(t=tm),53:dict(t=s16),54:dict(t=ac),55:dict(t=ti),56:dict(t=ti),57:dict(t=138.01),58:dict(t=tx)}
  d=test(b,() if k=='old' else (53,),ch,i)
  res=row(d)[:6]
  ok=res[0]==23 and not any(res[1:4]) and not res[5] and 'テキサス' in d.units
  out[k]=dict(result=res,ok=ok)
  if ok:
   kill=max(x['t'] for x in d.log if x['event']=='hit' and x['hp']==0 and x['t']>=130)
   tt=max(tx+.2,kill+.25)
   ev=[a for a in d.plan['events']]+[dict(a,t=max(a['t'],tt)) for a in p['events'][59:] if a['t']<=165 and (a['t']!=141.39 or d.dp>=-3)]
   g=fork34(b,dict(p,events=ev),165,lambda a:a.rng.seed(i))
   out[k].update(kill=kill,tail=[g.t,g.errors,g.leaks,[(x['t'],x['event'],x.get('name'))for x in g.log if x['t']>140 and x['event'] in ('skill','deploy','death','wait','skip') and '@' not in x.get('name','')]])
 return out
if __name__=='__main__':
 with Pool(6,initializer=init3) as pool:res=pool.map(compare,range(18000,18060))
 (OUT/'writer_check.json').write_text(json.dumps(res,ensure_ascii=False),encoding='utf8')
