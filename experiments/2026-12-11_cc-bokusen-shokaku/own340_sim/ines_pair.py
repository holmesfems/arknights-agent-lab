from own340_sim.ines_opt import *
options={'pair':[(267,1),(277,3)],'edge':[(267,3)],'mid':[(274,2)],'slow':[],'slower':[],'wall':[(267,1),(276,2)]}
def test(i):
 z=start(i)
 if z is None or z.t<266.9:return {}
 r={}
 for k,tiles in options.items():
  et={'slow':282,'slower':284}.get(k,280)
  ev=[stone(t,x,0) for t,x in tiles]+[ethan(et)]+[e for e in late() if e['t']>290 and e['t']!=335]+[ethan(et+55)]
  g=move(z,sorted(ev,key=lambda e:e['t']),450)
  r[k]=[g.victory(),g.t,g.leaks[0]['id'] if g.leaks else 0,g.errors,[(x['t'],x.get('name',x.get('pos'))) for x in g.log if x['t']>266.9 and x['event'] in ('deploy','skill','skip','stone')]]
 return r
if __name__=='__main__':
 ids=[r['i'] for r in json.loads((OUT/'ines_delay.json').read_text(encoding='utf8')) if r['delay']['t']>=266.9]
 runpool(ids,test,'ines_pair')
