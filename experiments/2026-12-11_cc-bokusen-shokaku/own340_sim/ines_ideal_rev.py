from own340_sim.ines_opt import *
ideal=pre(9000)
assert ideal.t==248.5 and ideal.kills==30 and all(ideal.enemies[j]['bind']>250 for j in (60,19))
def fixed(i):
 def change(a):
  a.dp=24
  a.stock_sp.add(MANTRA)
  a.rng.seed(i)
 out={}
 for t,rt in [(249.4,255.5)]:
  p=move(ideal,[dep(t,INES,(3,0)),skill(252.3,TRAG),ret(rt,INES),m(round(rt+.1,2))]+late(0,264.3),290,change)
  for x in [318,321]:
   ev=[ret(291.5),dep(301,SAIL,(3,0)),skill(311.5 if x==318 else 312.5,SAIL),ret(x-.2,SAIL),dep(x,INES,(3,0))]+[e for e in late() if e['t']>320]
   g=move(p,ev,450) if p.t>=290 and not p.errors else p
   out[str(x)]=[g.victory(),g.t,g.leaks[0]['id'] if g.leaks else 0,g.errors,[(x['t'],x['event'],x.get('name')) for x in g.log if x['t']>248.5 and x['event'] in ('deploy','skill','skip','retreat') and x.get('name') in (MANTRA,INES,SAIL)],[(x['action']['t'],x['before']['dp'],x['after']['dp']) for x in g.actions if x['action']['t']>=248.5]]
 return out
if __name__=='__main__':runpool(range(12000,12100),fixed,'ines_ideal_rev')
