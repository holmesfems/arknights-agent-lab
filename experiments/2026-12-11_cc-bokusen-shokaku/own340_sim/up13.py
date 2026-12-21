from own340_sim.up11 import *
def init13():
 global z
 z=sim16(upplan(),108602,103,Video2)
def run13(key):
 t2,tile,t3,key17=key
 p=upplan(t2=t2,t3=t3,extra=key17)
 ev=[e for e in p['events'] if 103<e['t']<=238.5]
 if tile:ev.append(stone(118.63,*tile))
 d=move(z,sorted(ev,key=lambda a:a['t']),238.6)
 return [key,d.t,d.kills,d.dp,str(d.errors[0]['reason']) if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',next((e['t']for e in d.log if e['event']=='kill' and e.get('id')==29),None),[(x['t'],x['name'])for x in d.log if x['event']=='death' and x['name'] in (TRAG,ASC)],[(x['t'],x.get('id')) for x in d.stage.events if x['op']=='write' and x.get('glyph')=='Camp']]
if __name__=='__main__':
 keys=[(t,tile,t3,e)for t in [103.3,103.6,104,104.4,104.8,105.5,106,106.5,107,107.5,108,109,110,111.54]for tile in [None,[7,2],[3,0],[4,1]]for t3 in [181.64,184] for e in [0,1]]
 with Pool(12,initializer=init13)as p,(OUT/'up13.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(run13,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
