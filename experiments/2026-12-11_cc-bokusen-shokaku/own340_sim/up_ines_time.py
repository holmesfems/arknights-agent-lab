from own340_sim.up_ines import *
def start():
 global b
 b={}
 for i in [3,5]:
  p=build_in(i,0,'up' if i==5 else 'down',33.2,(9,4))
  b[i]=(sim16(p,108602,31.2,Video2),p)
def run(k):
 i,y,t,tr=k
 z,p=b[i]
 ev=[dict(a,pos=[7,y],t=t) if a['t']==32.96 else dict(a,t=tr) if a['t']==33.2 else a for a in p['events'] if 31.2<a['t']<61]
 d=move(z,sorted(ev,key=lambda a:a['t']),61)
 return [k,d.t,(3,2)in d.stage.ridges,[a['id']for a in d.log if a['event']=='kill' and a['id']<3],d.errors[0]['reason'] if d.errors else 'ok',[a['t'] for a in d.log if a.get('source')==INES and a.get('target')==6][:1],[a['t'] for a in d.log if a.get('name')==TRAG and a['event']=='attack' and 6 in a['targets']][:1],[(a['t'],a['pos'])for a in d.log if a['event']=='burst' and a.get('id')==6][:1]]
if __name__=='__main__':
 with Pool(8,initializer=start)as pool,(OUT/'up_ines_time.jsonl').open('w')as out:
  for row in pool.imap(run,[(i,y,t,tr)for i,y in [(5,3),(5,4),(3,4)]for t in [31.4,31.8,32,32.3,32.6,32.96,33.4,34,34.6,35,35.6,36,37,38]for tr in [33.2,34.4,35.4] if abs(t-tr)>.09]):print(json.dumps(row),file=out,flush=True)
