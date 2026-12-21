from own340_sim.up_swap import swap,finalplan,sim16,Video2,TRAG,INES,stone,move,OUT,Pool,json
def build_in(i,sa,f,t,pos):
 p=swap(sa=(3,3),ch=(4,3),tx=(4,3),face='right') if sa else finalplan()
 ev=[]
 for a in p['events']:
  if a['t']==.57 and a.get('name')==INES:a=dict(a,pos=[9,i],facing=f)
  if a['t']==32.96:a=dict(a,pos=[7,3])
  if a['t']==25.4 and a.get('value')=='Stone':a=stone(25.4,*pos)
  if a['t']==33.2:a=dict(a,t=t)
  if a['t']==103.3:a=dict(a,t=t+70.1)
  ev.append(a)
 return dict(p,events=sorted(ev,key=lambda a:a['t']))
def trial(k):
 i,sa,f,t,pos=k
 p=build_in(*k)
 d=sim16(p,108602,61,Video2)
 wall=(3,2) in d.stage.ridges
 birds=[a['id'] for a in d.log if a['event']=='kill' and a['id']<3]
 if wall and not d.errors and not d.leaks and len(birds)==3:d=move(d,[a for a in p['events'] if 61<a['t']<=145],145)
 return [k,d.t,wall,birds,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok', [a['t']for a in d.log if a['event']=='attack' and a.get('name')==TRAG and 6 in a.get('targets',[])][:1],[(a['t'],a['pos']) for a in d.log if a['event']=='burst' and a.get('id')==6][:1],[(a['t'],a['name'])for a in d.log if a['event']=='death' and '@' not in a['name']][:3]]
if __name__=='__main__':
 keys=[(i,sa,f,t,pos)for t in [33.2,34.4,33.6,35,36,37] for sa in [0,1]for i,f in [(5,'down'),(5,'up'),(5,'left'),(3,'down')]for pos in [(9,4),(9,3),(9,5)]]
 with Pool(10)as pool,(OUT/'up_ines.jsonl').open('w')as out:
  for row in pool.imap(trial,keys):print(json.dumps(row),file=out,flush=True)
