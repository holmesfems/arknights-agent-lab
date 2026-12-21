from own340_sim.ethan145 import *
from v2_vanguards import CHIL
def anchor(i,before=False):
 s=move(base,pre,186.8,lambda a:a.rng.seed(i))
 if s.errors or s.leaks:return s
 s=move(s,[e for e in first if e!=stone(186.84,1,0)],191,lambda a:setattr(a,'dp',12))
 if s.errors or s.leaks:return s
 s=move(s,[dict(a,t=191.08) if a['t']==193.1 else a for a in mid]+[dict(a,t=223.85) if a['t']==223.71 else a for a in events(218.9,238.5)],238.6)
 if s.errors or s.leaks:return s
 d=move(s,tail,249,lambda a:a.stock_sp.update(['テキサス',MANTRA]))
 if d.errors or d.leaks:return d
 return move(d,[dict(remove(249.17),pos=[3,0]),dep(249.2,INES,(3,0)),skill(252.3,TRAG),ret(255.5,INES),m(255.6),skill(261.8,MANTRA)]+([] if before else [skill(264.3,ASC)]),264.2 if before else 264.5)
def scan(i):
 d=anchor(i)
 if d.errors or d.leaks:return [i,d.t,str(d.errors)[:60]]
 k=[i,d.kills,d.dp,[(j,round(e['hp']),[round(y,1) for y in e['pos']]) for j,e in d.enemies.items() if '挟潮' in e['name']]]
 s=move(d,[ethan(280)],290)
 return k+[s.t,s.kills,TRAG in s.units,s.leaks[:1]]
if __name__=='__main__':
 ids=[a[0] for path in OUT.glob('ethan145_*.jsonl') for a in map(json.loads,path.read_text(encoding='utf8').splitlines()) if a[1] and a[2][0]>=264.5][:70]
 with Pool(12) as p:
  with (OUT/'late264_boards.jsonl').open('w',encoding='utf8') as f:
   for row in p.imap(scan,ids):print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
