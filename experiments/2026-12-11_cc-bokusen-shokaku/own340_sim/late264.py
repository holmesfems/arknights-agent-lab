from own340_sim.late264_board import *
from collections import Counter
def init264(board):
 global d
 d=anchor(board)
 assert d.t==264.5 and d.kills==34
 d.dp=-4
def ops264(key):
 if key=='holdbag':return [e for e in ops264('bag') if e['t'] not in (342.9,)]
 if key=='chil2':return [dict(e,t=291.6) if e['t']==283 else e for e in ops264('chil')]
 if key=='delay':return [dict(e,t=283 if e['t']==280 else 338) if e['t'] in (280,335) else e for e in ops264('base')]
 if key=='save':return [dict(e,t=296) if e['t']==291.5 else e for e in ops264('base')]
 a=[]
 if key.startswith('S'):
  a=[stone(float(key[3:]),int(key[1]),int(key[2]))]
 if key in ['early','bag','chil','bag3','bag2']:
  a=[ret(264.6)]
  if key.startswith('bag'):
   pos={'bag':(7,1),'bag3':(3,0),'bag2':(7,2)}[key]
   a+=[dict(dep(280.2,BAG,pos),facing='down' if key=='bag' else 'right'),ret(289,BAG)]
  if key=='chil':a+=[dep(283,CHIL,(7,1)),ret(292,CHIL)]
 else:a+=[ret(291.5)]
 return sorted(a+[ethan(280),dep(301,SAIL,(3,0)),skill(312.5,SAIL),ret(320.8,SAIL),dep(321,INES,(3,0))]+[e for e in late() if e['t']>320]+[ret(342.1,INES),dict(dep(342.9,BAG,(7,1)),facing='up')],key=lambda a:a['t'])
def test264(arg):
 i,key=arg
 s=move(d,ops264(key),450,lambda a:a.rng.seed(i))
 ops=[[x['action']['t'],x['before']['dp'],x['after']['dp']] for x in s.actions if x['action']['t']>264.5]
 log=[a for a in s.log if a['t']>=264.5]
 return [key,i,s.t,s.victory(),s.leaks[0]['id'] if s.leaks else None,[(x['t'],x['reason']) for x in s.errors],[(x['t'],x.get('name')) for x in log if x['event']=='death' and x.get('name') in (TRAG,BAG,CHIL)],[(x['t'],x['id']) for x in log if x['event']=='kill' and '挟潮' in x['name']],[(x['t'],x['id'])for x in log if x['event']=='slow' and x['id'] in (47,48,51)],ops,[(x['t'],x['why'])for x in log if x['event']=='try10'],[(e['t'],e.get('name')) for e in log if e['event'] in ('deploy','skill') and e.get('name') in (SAIL,TRAG,BAG,CHIL,INES)]]
if __name__=='__main__':
 board,start,n=map(int,sys.argv[1:4])
 keys=sys.argv[4:]
 with Pool(12,initializer=init264,initargs=(board,)) as p,(OUT/f'late264_{board}_{start}.jsonl').open('w',encoding='utf8') as f:
  for j,row in enumerate(p.imap(test264,((i,k)for i in range(start,start+n)for k in keys))):
   print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
   if j%100==99:print(j+1,flush=True)
