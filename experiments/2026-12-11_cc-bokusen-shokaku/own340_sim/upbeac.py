from own340_sim.up_open import *
from battle import TILES,BANNED
def config(pos,f,up=True):
 p=plan(up)
 p['events']=[dict(a,pos=list(pos),facing=f) if a['t']==.57 and a.get('name')==INES else a for a in p['events']]
 return p
def run(key):
 pos,f=key
 p=config(pos,f)
 s=sim16(p,108602,57.8,Video2)
 early=[(e['t'],e['pos'])for e in s.log if e.get('id')==6 and e['event']=='burst']
 if s.errors or s.leaks:return [key,s.t,str(s.errors or s.leaks)[:60]]
 keep=(4,3)not in s.reserved()
 d=move(s,[a for a in p['events'] if 57.8<a['t']<145 and (a['t']!=57.82 or keep)],145)
 return [key,d.t,d.kills,d.dp,str(d.errors[0]['reason']) if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',list(s.stage.ridges),early,keep,[(e['t'],e['name'])for e in d.log if e['event']=='death' and '@' not in e['name']]]
if __name__=='__main__':
 keys=[(q,f) for q,t in TILES.items() if t['buildableType']=='MELEE' and q not in BANNED and q not in [(3,1),(4,2)]for f in ('up','left','down','right')]
 with Pool(12) as p,(OUT/'upbeac.jsonl').open('w',encoding='utf8') as out:
  for row in p.imap(run,keys):print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
