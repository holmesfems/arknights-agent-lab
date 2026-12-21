from own340_sim.late264 import *
def make(i,end=252.1):
 s=move(base,pre,186.8,lambda a:a.rng.seed(i))
 if not s.errors and not s.leaks:s=move(s,first,191,lambda a:setattr(a,'dp',13))
 if not s.errors and not s.leaks:s=move(s,[dict(a,t=191.08) if a['t']==193.1 else a for a in mid]+[dict(a,t=223.85) if a['t']==223.71 else a for a in events(218.9,238.5)],238.6)
 if not s.errors and not s.leaks:s=move(s,tail,249,lambda a:a.stock_sp.update(['テキサス',MANTRA]))
 if not s.errors and not s.leaks:s=move(s,[dict(remove(249.25),pos=[3,0]),dep(249.3,INES,(3,0))],end,lambda a:setattr(a,'dp',20))
 return s
def order(t):
 ev=[ret(255.95,INES),m(256),skill(261.8,MANTRA),skill(268.9,ASC),skill(t,TRAG)]
 ev+=[dict(a,t=round(t+70,3))if a['t']==322.3 else dict(a,t=323.9) if a['t']==322.4 else a for a in ops264('base')]
 return sorted(ev,key=lambda a:a['t'])
def scan(i):
 s=make(i)
 if s.t!=252.1 or s.errors:return [i,s.t,str(s.errors)[:80]]
 seq=[i,s.kills,s.dp,(3,0) in s.stones]
 s.dp=9
 for end in (261.9,278.9,290.5):
  s=move(s,[a for a in order(252.3) if a['t']>s.t],end)
  seq.append([s.t,s.kills,s.dp])
  if s.errors or s.leaks:break
 return seq+[str(s.errors or s.leaks)[:100],[(j,round(e['pos'][0],2),round(e['pos'][1],2)) for j,e in s.enemies.items() if e['name'] in ('旺財','浪裏玄跳') and e['pos'][0]<6]]
if __name__=='__main__':
 ids=[a[0] for path in OUT.glob('ethan145_*.jsonl') for a in map(json.loads,path.read_text(encoding='utf8').splitlines()) if a[1] and a[2][0]>=264.5]
 with Pool(12) as p,(OUT/'trag289_boards.jsonl').open('w',encoding='utf8') as f:
  for row in p.imap(scan,sorted(ids)[:65]):print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
