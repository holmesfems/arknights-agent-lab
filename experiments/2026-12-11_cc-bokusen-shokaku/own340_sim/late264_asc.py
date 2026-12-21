from own340_sim.late264 import *
import own340_sim.late264 as L
def prepare(board):
 global origin
 origin=anchor(board,True)
 assert origin.t==264.2 and origin.kills==34
 origin.dp=-4
def case(arg):
 i,key=arg
 t=float(key[1:])
 def fix(a):
  a.rng.seed(i)
  if key[0]=='N':
   for j in (47,48,51):a.enemies[j]['nerve']=0
 s=move(origin,[skill(t,ASC)]+ops264('base'),450,fix)
 log=[a for a in s.log if a['t']>=264.2]
 return [key,i,s.t,s.victory(),s.leaks[0]['id'] if s.leaks else None,[(x['t'],x['reason'])for x in s.errors],[(x['t'],x['name'])for x in log if x['event']=='death' and x.get('name')==TRAG],[(x['t'],x['id'])for x in log if x['event']=='kill' and '挟潮' in x['name']],[],[],[],[(a['t'],a['id'])for a in log if a['event']=='writer' and a.get('target')==TRAG],[(a['t'],a.get('name'))for a in log if a['event']=='skill' and a.get('name')==ASC]]
if __name__=='__main__':
 board,start,n=map(int,sys.argv[1:4])
 with Pool(12,initializer=prepare,initargs=(board,)) as p,(OUT/f'late264_{board}_{start}.jsonl').open('w',encoding='utf8') as f:
  for row in p.imap(case,((i,k)for i in range(start,start+n)for k in sys.argv[4:])):
   print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
