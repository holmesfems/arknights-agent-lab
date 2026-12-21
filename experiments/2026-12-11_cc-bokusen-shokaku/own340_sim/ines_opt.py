from own340_sim.ines_upper import *
from multiprocessing import Pool
def start(i):
 s=pre(i)
 if s.t<248.5 or s.errors:return None
 return move(s,[dep(249.4,INES,(3,0)),skill(252.3,TRAG),ret(255.5,INES),m(255.6)]+late(0,264.3),266.9,lambda a:a.stock_sp.add(MANTRA))
def finish(p,ti=301,rt=304,pos=3,ss=317.5):
 tail=[ret(291.5),dep(ti,INES,(pos,0)),ret(rt,INES),dep(rt+.3,SAIL,(3,0)),skill(ss,SAIL)]+[e for e in late() if e['t']>320]
 g=move(p,tail,450)
 return [g.victory(),g.t,g.leaks[0]['id'] if g.leaks else 0,g.errors,[(x['t'],x['name']) for x in g.log if x['t']>290 and x['event'] in ('deploy','skill','skip') and x.get('name') in (INES,SAIL)]]
def trial(i):
 z=start(i)
 if not z or z.t<266.9:return {}
 r={}
 for x in [0,2,1]:
  p=move(z,([stone(267,x,0)] if x else [])+[ethan(280)],290)
  if p.t<290 or p.errors:
   r[str(x)]=[False,p.t,p.leaks[0]['id'] if p.leaks else 0,p.errors,[]]
   continue
  r[str(x)]=finish(p)
  if not x:
   for k,args in [('hold',(301,307)),('fast',(299,303)),('wait',(303,306)),('near',(301,304,2)),('long',(301,310)),('rush',(299,305,3,315))]:
    r[k]=finish(p,*args)
 return r
def runpool(ids,task,name):
 with Pool(5) as pool:
  rows={}
  for i,r in zip(ids,pool.imap(task,ids)):
   rows[i]=r
   if len(rows)%10==0:save(rows,name)
 save(rows,name)
def save(rows,name):
 (OUT/(name+'.json')).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':
 ids=[r['i'] for r in json.loads((OUT/'ines_delay.json').read_text(encoding='utf8')) if r['delay']['t']>=266.9]
 runpool(ids,trial,'ines_opt')
