from own340_sim.trag289_board import *
def init289(b):
 global d
 d=make(b)
 assert d.t==252.1 and d.kills==30
 d.dp=9
def test289(arg):
 i,t=arg
 s=move(d,order(t),450,lambda a:a.rng.seed(i))
 log=[x for x in s.log if x['t']>=252.1]
 return [t,i,s.t,s.kills,s.victory(),s.leaks[:1],[(x['t'],x['reason']) for x in s.errors],[(x['t'],x['name']) for x in log if x['event']=='death' and x['name'] in (TRAG,ASC)],[(x['t'],x['name'])for x in log if x['event']=='skill' and x['name'] in (TRAG,ASC,'イーサン',MANTRA,SAIL,INES)],[(x['t'],x['id'])for x in log if x['event']=='kill' and '挟潮' in x['name']],[(x['action']['t'],x['before']['dp'],x['after']['dp']) for x in s.actions if x['action']['op']=='deploy' and x['action']['t']>300]]
if __name__=='__main__':
 b,start,n=map(int,sys.argv[1:4])
 with Pool(12,initializer=init289,initargs=(b,)) as p,(OUT/f'trag289_{b}_{start}.jsonl').open('w',encoding='utf8') as f:
  for row in p.imap(test289,((i,float(k)) for i in range(start,start+n) for k in sys.argv[4:])):
   print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
