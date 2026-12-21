from own340_sim.upsearch import *
def run2(key):
 q,f,t,pos=key
 p=config(q,f)
 p['events']=sorted([dict(a,t=t,pos=pos) if a['t']==25.4 and a.get('value')=='Stone' else a for a in p['events']],key=lambda a:a['t'])
 z=sim16(p,108602,32.8,Video2)
 if z.errors or z.leaks:return [key,z.t,str(z.errors or z.leaks)[:52]]
 return check(z,p['events'],key)
if __name__=='__main__':
 keys=[(q,f,t,pos) for q in [(7,3),(7,4),(7,5),(9,4),(9,5),(8,5),(4,3),(3,3),(6,1),(7,2)]for f in ('up','left','down','right')for t,pos in [(25.4,[9,3]),(25.4,[9,4]),(25.4,[9,5]),(25.8,[9,4]),(25.4,[8,3])]]
 with Pool(12)as p,(OUT/'upb2.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(run2,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
