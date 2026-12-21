from own340_sim.validate47 import *
def ref(early=False):
 ev=[]
 for a in q['events']:
  if a['t']<=290:continue
  if a.get('pos')==[4,0]:a=dict(a,pos=[3,0])
  if a.get('name')=='バグパイプ' and a['op']=='deploy':a=dict(a,facing='up')
  if early and a['t']==302.9:a=ethan(290.1)
  ev.append(a)
 return sorted(ev,key=lambda a:a['t'])
def verify():
 rows=[]
 for x in (-1,2):
  for name,ops in [('video',ref()),('early',ref(True)),('swap',strat(1 if x==-1 else 5))]:
   ev=([stone(267,2)] if x==2 else [])+ops
   d=fork34(c,dict(v,events=v['events']+ev),450,adjust)
   rows.append(dict(stone=x,case=name,ops=ev,t=d.t,kills=d.kills,win=d.victory(),leaks=d.leaks,errors=d.errors,log=[a for a in d.log if a['t']>=267 and (a['event'] in ('skill','wait','skip','deploy','death','flag_throw','flag_impact','retreat','kill') or a['event']=='slow' and a['id']==55)],actions=[a for a in d.actions if a['action']['t']>=267]))
   print(x,name,d.t,d.kills,d.leaks[:1],d.errors[:1])
 (OUT/'video47.json').write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding='utf8')
if __name__=='__main__':verify()
