from own340_sim.ines_opt import *
def early(i):
 s=move(c,[dict(a,t=247.78) if a['t']==247.99 else a for a in v['events'] if 238.6<a['t']<=248.2],248.3,lambda z:(adjust(z),z.rng.seed(i)))
 if s.t<248.3 or s.errors:return {}
 p=move(s,[dep(248.4,INES,(3,0)),skill(252.3,TRAG)],254.6,lambda a:a.stock_sp.add(MANTRA))
 r=dict(hits=[(x['t'],x['target']) for x in p.log if x['event']=='hit' and x.get('source')==INES and 248.4<x['t']<250])
 for rt in (254.8,255.5,256.3):
  g=move(p,[ret(rt,INES),m(round(rt+.1,2))]+late(0,264.3),450) if p.t>=254.6 and not p.errors else p
  r[str(rt)]=[g.victory(),g.t,g.leaks[0]['id'] if g.leaks else 0,g.errors,[(x['t'],x['name']) for x in g.log if x['t']>=248.4 and x['event'] in ('deploy','skill','skip') and x.get('name') in (INES,SAIL,MANTRA)],[(x['action']['t'],x['before']['dp'],x['after']['dp']) for x in g.actions if 248.4<=x['action']['t']<257]]
 return r
if __name__=='__main__':
 ids=[r['i'] for r in json.loads((OUT/'ines_delay.json').read_text(encoding='utf8'))]
 runpool(ids,early,'ines_early')
