from own340_sim.ines_close import *
a=json.loads((OUT/'ines_delay.json').read_text(encoding='utf8'))
b=json.loads((OUT/'ines_margin.json').read_text(encoding='utf8'))
def cross(i):
 out={}
 for t,f,k in [(249.4,a,'delay'),(249.2,b,'early')]:
  prior=next(x[k] for x in f if x['i']==i)
  if prior['t']<290:
   out[str(t)]=[False,prior['t'],prior['leak'][0]['id'],prior['err'],[]]
   continue
  ev=[dep(t,INES,(3,0)),skill(252.3,TRAG),ret(255.5,INES),m(255.6),skill(261.8,MANTRA),skill(264.3,ASC),ethan(280),ret(291.5),dep(301,SAIL,(3,0)),skill(312.5,SAIL),ret(320.8,SAIL),dep(321,INES,(3,0))]+[e for e in late() if e['t']>320]+[ret(342.1,INES),dict(dep(342.9,BAG,(7,1)),facing='up')]
  d=move(pre(i),ev,450,lambda z:z.stock_sp.add(MANTRA))
  out[str(t)]=[d.victory(),d.t,d.leaks[0]['id'] if d.leaks else 0,d.errors,[(x['t'],x['event'],x.get('name')) for x in d.log if x['t']>=301 and x['event'] in ('deploy','skill','skip','retreat') and x.get('name') in (MANTRA,INES,SAIL,BAG)]]
 return out
if __name__=='__main__':runpool([x['i'] for x in a],cross,'ines_cross')
