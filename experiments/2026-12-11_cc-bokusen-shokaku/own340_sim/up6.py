from own340_sim.up5 import *
def setup6():
 global z
 z=sim16(dict(P,events=candidate()),108602,45,Video2)
def tail6(k):
 skip,t,c=k
 return sorted([dict(a,t=t) if a['t']==111.54 else dict(a,t=c) if a['t']==76.32 else a for a in candidate() if a['t']>45 and a['t']<186.8 and a['t']not in skip],key=lambda a:a['t'])
def run6(k):
 d=move(z,tail6(k),186.8)
 return [k,d.t,d.kills,d.dp,str(d.errors[0]['reason'])if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',[(x['t'],x['id']) for x in d.log if x['event']=='kill' and x['id']in(6,19,29,60)],[(x['t'],x['name']) for x in d.log if x['event']=='death' and '@'not in x['name']],list(d.stage.ridges)]
if __name__=='__main__':
 keys=[(skip,t,c) for skip in [[],[46.82],[50.94],[55.06],[46.82,50.94],[46.82,55.06],[50.94,55.06],[46.82,50.94,55.06]]for t in [103.3,104.5,105.8,107,108.5,109.8,110.5,111.54,112.5,114.5]for c in [76.32,79,82]]
 with Pool(12,initializer=setup6)as p,(OUT/'up6.jsonl').open('w',encoding='utf8')as out:
  for row in p.imap(run6,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
