from own340_sim.up14 import *
def swap(sa=(4,3),ch=(3,3),tx=(3,3),face='down'):
 p=finalplan(t3=181.64)
 return dict(p,events=[dict(a,pos=list(sa),facing=face) if a['t']==.57 and a.get('name','').startswith('凛') else dict(a,pos=list(tx)) if a['t']==2.91 else dict(a,pos=list(ch)) if a['t']==4.33 and a['op']=='deploy' else a for a in p['events']])
def delay(t,**kw):
 p=swap(**kw)
 return dict(p,events=[dict(a,t=round(t+a['t']-19.27,4)) if 19.27<=a['t']<=19.38 else a for a in p['events']])
def fix(t=20.9,x=None,**kw):
 p=delay(t,**kw)
 ev=[]
 for a in p['events']:
  if a['op']=='device' and a['t']==25.4:
   if not x:continue
   a=stone(27.05,*x)
  elif x and a['t']==29.88:a=dict(a,t=31.2)
  ev.append(a)
 return dict(p,events=sorted(ev,key=lambda a:a['t']))
def alt(t=20.9,rt=29.48,**kw):
 p=fix(t,**kw)
 return dict(p,events=sorted([dict(a,t=rt) if a['t']==31.1 else a for a in p['events']],key=lambda a:a['t']))
class Late(Video2):
 ignore_before=0
 def in_range(self,e,u,*args,**kw):
  if u.get('name')==TRAG and e.get('id')==6 and self.t<self.ignore_before:return False
  return super().in_range(e,u,*args,**kw)
def start():
 global bases
 bases=[]
 for p in [finalplan(),swap(sa=(3,3),ch=(4,3),tx=(4,3),face='right'),alt()]:
  bases.append((sim16(p,108602,31.5,Late),p))
def trial(k):
 i,t,l=k
 b,p=bases[i]
 es=[dict(a,t=t) if a['t']==33.2 else a for a in p['events'] if 31.5<a['t']<62]
 d=move(b,sorted(es,key=lambda a:a['t']),61,lambda x:setattr(x,'ignore_before',l))
 return [i,t,l,(3,2)in d.stage.ridges,[(a['t'],a['pos'])for a in d.log if a['event']=='burst' and a.get('id')==6], [a['t']for a in d.log if a['event']=='attack' and a.get('name')==TRAG and 6 in a.get('targets',[])][:1],d.t, [a['id']for a in d.log if a['event']=='kill' and a['id']<3]]
if __name__=='__main__':
 Late.ignore_before=0
 with Pool(8,initializer=start)as pool,(OUT/'up_swap.jsonl').open('w')as f:
  for row in pool.imap(trial,[(i,t,l)for t in [33.2,33.6,34.0,34.4,35,35.4,36,36.6,36.8,36.9,37,37.1,37.2,37.4,38,39,40,41,42,43,44,45]for i in range(3)for l in [0,45,46.5]]):print(json.dumps(row),file=f,flush=True)
