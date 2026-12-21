from own340_sim.react47 import *
from own340_sim.fast47 import ops
def moved(a,b):
 return [i for i in [30,55] if i in a.enemies and i in b.enemies and sum((x-y)**2 for x,y in zip(a.enemies[i]['pos'],b.enemies[i]['pos']))>=.05**2]
def run(i):
 s=z
 plan=ops(2)
 a=fork34(s,dict(v,events=s.plan['events']+plan),298,lambda z:z.rng.seed(i))
 def advance(u,t,events=plan):
  return play(u,[e for e in events if e['t']>u.t],t) if not (u.errors or u.leaks) else u
 b=advance(a,298.6)
 move=moved(a,b)
 def branch(early):
  ev=[dict(e,t=298.8) if early and e['t']==301 else e for e in plan]
  f=advance(b,315,ev)
  g=advance(f,315.6,ev)
  shift=moved(f,g)
  def end(flag):return outcome(advance(g,450,[dict(e,t=315.8) if flag and e['t']==317.5 else e for e in ev]))
  return [end(False),end(True),shift]
 normal=branch(False)
 quick=branch(True)
 choice=quick if move else normal
 return dict(seed=i,standard=normal[0],early=quick[1],ines=quick[0],flag=normal[1],motion=choice[int(bool(choice[2]))],first=move,second=choice[2])
if __name__=='__main__':
 from multiprocessing import Pool
 ids=[a['seed'] for a in json.loads((OUT/'ready280.json').read_text(encoding='utf8')) if a['late'] and a['bag'] and a['t']>=298.6]
 with Pool(2) as pool:rows=pool.map(run,ids,chunksize=2)
 (OUT/'motion280.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for k in ('standard','early','ines','flag','motion'):
  print(k,sum(x[k][0] for x in rows),sum(bool(x[k][3]) for x in rows))
