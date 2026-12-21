from own340_sim.ines_opt import *
ideal=pre(9000)
assert ideal.t==248.5 and ideal.kills==30 and all(ideal.enemies[j]['bind']>250 for j in (60,19))
def fixed(i):
 def change(a):
  a.dp=24
  a.stock_sp.add(MANTRA)
  a.rng.seed(i)
 out={}
 for t,rt in [(249.4,255.5),(248.6,256.3),(249.2,255.5)]:
  p=move(ideal,[dep(t,INES,(3,0)),skill(252.3,TRAG),ret(rt,INES),m(round(rt+.1,2))]+late(0,264.3),266.9,change)
  for x in ([0,1] if t==249.4 else [0]):
   ev=([stone(267,x,0)] if x else [])+[e for e in late() if e['t']>267]
   g=move(p,ev,450) if p.t>=266.9 and not p.errors else p
   out[str(t)+('stone' if x else '')]=[g.victory(),g.t,g.leaks[0]['id'] if g.leaks else 0,g.errors,[(x['t'],x['event'],x.get('name')) for x in g.log if x['t']>248.5 and x['event'] in ('deploy','skill','skip','retreat') and x.get('name') in (MANTRA,INES,SAIL)],[(x['action']['t'],x['before']['dp'],x['after']['dp']) for x in g.actions if x['action']['t']>=248.5]]
 return out
if __name__=='__main__':runpool(range(12000,12100),fixed,'ines_ideal')
