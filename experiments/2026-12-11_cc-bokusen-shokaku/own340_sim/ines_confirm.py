from own340_sim.ines_close import *
def confirm(i):
 def change(a):
  a.dp=24
  a.stock_sp.add(MANTRA)
  a.rng.seed(i)
 ev=[dep(249.4,INES,(3,0)),skill(252.3,TRAG),ret(255.5,INES),m(255.6),skill(261.8,MANTRA),skill(264.3,ASC),ethan(280),ret(291.5)]
 p=move(ideal,ev,300,change)
 out={}
 for rev in (False,True):
  tail=[dep(301,SAIL,(3,0)),skill(312.5,SAIL),ret(320.8,SAIL),dep(321,INES,(3,0))] if rev else [a for a in late() if 301<=a['t']<320]
  g=move(p,tail+[e for e in late() if e['t']>320],341.9) if p.t>=300 and not p.errors and not p.leaks else p
  for bag in (False,True):
   end=[ret(342.1,INES if rev else SAIL),dict(dep(342.9,BAG,(7,1)),facing='up')] if bag else []
   d=move(g,end,450) if g.t>=341.9 and not g.errors and not g.leaks else g
   out[('rev' if rev else 'old')+('Bag' if bag else '')]=[d.victory(),d.t,d.leaks[0]['id'] if d.leaks else 0,d.errors,[(x['t'],x['event'],x.get('name')) for x in d.log if x['t']>=301 and x['event'] in ('deploy','skill','skip','retreat') and x.get('name') in (MANTRA,INES,SAIL,BAG)],[(x['action']['t'],x['before']['dp'],x['after']['dp']) for x in d.actions if x['action']['t']>=291]]
 return out
if __name__=='__main__':runpool(range(13000,13100),confirm,'ines_confirm')
