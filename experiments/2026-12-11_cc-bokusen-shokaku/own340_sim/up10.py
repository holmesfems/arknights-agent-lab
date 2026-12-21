from own340_sim.up9 import *
def init10():
 global z
 z=sim16(build9(),108602,125.5,Video2)
def scan10(k):
 t,u=k
 a=move(z,[e for e in candidate() if 125.5<e['t']<=129]+late8((t,u,133.81,u+.1)),145)
 return [t,u,a.t,next((x['t']for x in a.log if x['event']=='kill' and x.get('id')==29),None),str(a.errors or a.leaks)[:60]]
if __name__=='__main__':
 keys=[(round(129.8+i/30,7),round(134.2+j/30,7))for i in range(7)for j in range(36)]
 with Pool(8,initializer=init10)as p,(OUT/'up10.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(scan10,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
