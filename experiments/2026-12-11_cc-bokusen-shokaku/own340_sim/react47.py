from own340_sim.validate47 import *
def free(s):
 return [i for i in (30,55) if (e:=s.enemies.get(i)) and e['bind']<s.t and e['stun']<s.t and not e['block']]
def outcome(s):
 return [s.victory(),s.t,s.leaks[0]['id'] if s.leaks else 0,s.errors[:1]]
def trial(i):
 s=prep(2)
 plan=strat(5)
 a=fork34(s,dict(v,events=s.plan['events']+plan),298.6,lambda y:y.rng.seed(i))
 if a.leaks or a.errors:return [i,None,outcome(a)]
 danger=free(a)
 ev=[dict(e,t=298.8) if danger and e['t']==301 else e for e in plan if e['t']>298.6]
 f=play(a,ev,315.6)
 hits=[(e['t'],e['target']) for e in f.log if e['t']>=298 and e.get('source')=='イネス' and e['event']=='hit' and e['target'] in (30,55)]
 if f.leaks or f.errors:return [i,danger,outcome(f),hits]
 flag=free(f)
 tail=[e for e in ev if e['t']>315.6]
 g=play(f,tail,450)
 h=play(f,[dict(e,t=315.8) if e['t']==317.5 else e for e in tail],450) if flag else g
 return [i,danger,outcome(g),hits,flag,outcome(h)]
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool:rows=pool.map(trial,range(2000,2100))
 (OUT/'react47.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 print(sum(bool(r[1]) for r in rows),sum(r[2][0] for r in rows),sum(bool(r[4]) for r in rows if len(r)>4),sum(r[-1][0] for r in rows if len(r)>4))
