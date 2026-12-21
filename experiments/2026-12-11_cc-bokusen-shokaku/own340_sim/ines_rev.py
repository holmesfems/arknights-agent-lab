from own340_sim.ines_opt import *
def reverse(i):
 z=start(i)
 p=move(z,[ethan(280),ret(291.5)],290)
 if p.t<290 or p.errors:return {}
 r={}
 for k,ss,ti in [('a',309,314),('b',311.5,318),('c',312.5,321),('d',307,311.5),('e',310.5,315.5)]:
  g=move(p,[ret(291.5),dep(301,SAIL,(3,0)),skill(ss,SAIL),ret(ti-.2,SAIL),dep(ti,INES,(3,0))]+[e for e in late() if e['t']>320],450)
  r[k]=[g.victory(),g.t,g.leaks[0]['id'] if g.leaks else 0,g.errors,[(x['t'],x['event'],x.get('name')) for x in g.log if x['t']>=301 and x['event'] in ('deploy','skill','skip','retreat') and x.get('name') in (INES,SAIL)]]
 return r
if __name__=='__main__':
 ids=[r['i'] for r in json.loads((OUT/'ines_delay.json').read_text(encoding='utf8')) if r['delay']['t']>=290]
 runpool(ids,reverse,'ines_rev')
