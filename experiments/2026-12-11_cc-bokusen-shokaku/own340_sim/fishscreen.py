from own340_sim.fast47 import *
from collections import Counter
def setup(trag=252.2,man=261.8,asc=264):
 seq=[dict(a,t={252.2:trag,261.8:man,264:asc}.get(a['t'],a['t'])) for a in v['events']]
 return dict(v,events=sorted(seq,key=lambda e:e['t']))
def start(cfg):
 p=setup(*cfg)
 return fork34(c,p,264.1,adjust)
def screen(cfg):
 s=start(cfg)
 if s.t<264.1 or s.errors:return [cfg,s.t,s.leaks or s.errors]
 e=s.enemies.get(30)
 return [cfg,s.t,s.kills,tuple(round(x,2) for x in e['pos']) if e else None,round(e['hp']) if e else 0,[(a['t'],a.get('name')) for a in s.log if a['t']>=252 and a['event']=='skill']]
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool:
  rows=pool.map(screen,[(t/10,261.8,264) for t in range(2519,2620,4)]+[(252.2,261.8,t/10) for t in range(2558,2640,5)])
 (OUT/'fishscreen.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 print([a[:5] for a in rows if len(a)>3])
