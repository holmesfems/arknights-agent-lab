from own340_sim.ines_opt import *
def flags(i):
 z=start(i)
 p=move(z,[ethan(280),ret(291.5),dep(301,INES,(3,0)),ret(304,INES),dep(304.3,SAIL,(3,0))],311)
 if p.t<311 or p.errors:return {}
 r={}
 for t in [311.5,313.5,315.5,319.5]:
  g=move(p,[skill(t,SAIL)]+[e for e in late() if e['t']>320],450)
  r[str(t)]=[g.victory(),g.t,g.leaks[0]['id'] if g.leaks else 0,g.errors,[x for x in g.log if x['event']=='flag_impact' and x['t']>311]]
 return r
if __name__=='__main__':
 ids=[r['i'] for r in json.loads((OUT/'ines_delay.json').read_text(encoding='utf8')) if r['delay']['t']>=311]
 runpool(ids,flags,'ines_flags')
