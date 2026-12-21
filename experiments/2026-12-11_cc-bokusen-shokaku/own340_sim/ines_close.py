from own340_sim.ines_ideal_rev import *
from v2_sim import BAG
def close(i):
 def change(a):
  a.dp=24
  a.stock_sp.add(MANTRA)
  a.rng.seed(i)
 ev=[dep(249.4,INES,(3,0)),skill(252.3,TRAG),ret(255.5,INES),m(255.6),skill(261.8,MANTRA),skill(264.3,ASC),ethan(280),ret(291.5),dep(301,SAIL,(3,0)),skill(312.5,SAIL),ret(320.8,SAIL),dep(321,INES,(3,0))]+[e for e in late() if e['t']>320]
 p=move(ideal,ev,341.9,change)
 if p.t<341.9 or p.errors:return {}
 out={}
 for k,pos,f in [('base',None,None),('video',(7,1),'up'),('exit',(3,0),'right'),('near',(5,0),'left')]:
  tail=[ret(342.1,INES),dict(dep(342.9,BAG,pos),facing=f)] if pos else []
  g=move(p,tail,450)
  out[k]=[g.victory(),g.t,g.leaks[0]['id'] if g.leaks else 0,g.errors,[(x['t'],x['event'],x.get('name')) for x in g.log if x['t']>=341.9 and x['event'] in ('deploy','skill','skip','retreat') and x.get('name') in (MANTRA,INES,BAG)],sum(x.get('trigger')==BAG for x in g.log if x['t']>342)]
 return out
if __name__=='__main__':
 ids=[int(i) for i,x in json.loads((OUT/'ines_ideal_rev.json').read_text(encoding='utf8')).items() if x['321'][1]>=341.9]
 runpool(ids,close,'ines_close')
