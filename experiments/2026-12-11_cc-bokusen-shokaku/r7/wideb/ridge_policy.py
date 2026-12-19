"""Test the 311.8s conditional retreat after the measured 104s gauge and ridge change."""
from ridge_late import *
def replay(job):
 seed,bag,ines=job
 a=chart(104,(6,2),(5,0),145,bag,stone_t=108.5)
 updates={42:bag+.75,48:175.5,50:181,51:ines,74:265.2}
 a=sorted([dict(e,t=updates.get(i,e['t'])) for i,e in enumerate(a)],key=lambda x:x['t'])
 phase=461 if seed%2==0 else 445
 c=setup(a,seed,phase)
 assert c.run(500,pause=139)==c
 c=branch(c,21,False)
 r=c.run(500,pause=294.3)
 held=r==c and (3,0) in c.reserved()
 if held:
  q=sorted([dict(e,t=299) if i==80 else e for i,e in enumerate(a)],key=lambda e:e['t'])
  c=c.fork(dict(c.plan,events=q))
  r=c
 if r==c:r=c.run(500,pause=311.8)
 retreat=r==c and 'バグパイプ' in c.units
 if retreat:
  q=sorted(c.plan['events']+[dict(t=311.8,op='retreat',name='バグパイプ')],key=lambda e:e['t'])
  c=c.fork(dict(c.plan,events=q))
  r=c
 if r==c:r=c.run(500)
 if c.kills==57 and not c.errors and not c.leaks:
  # Replay just the actions that took place; a win can precede the final scheduled action.
  from six import start, T
  check=start(dict(T,events=c.accepted),seed,'launch')
  assert check.run(500,pause=104.811)==check and check.dp==16
  check.rec.phase=phase
  assert check.run(500,pause=139)==check
  check=branch(check,21,False)
  fixed=check.run(500)
  assert check.t==c.t and check.kills==57 and check.done==len(c.accepted)
  r=fixed
 if r['outcome']=='VICTORY':
  assert c.kills==57 and c.life==1 and not c.errors and not c.leaks
  (HERE/f'ridge_win_{seed}_{bag}_{ines}.json').write_text(json.dumps(dict(seed=seed,phase=phase,windup=21,finish_step=False,branch_at=139,accepted=c.accepted),ensure_ascii=False,indent=2),'utf8')
 return [seed,bag,ines,round(c.t,2),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome'],held,retreat]
if __name__=='__main__':
 import sys
 seeds=range(2600,2728) if 'fresh' in sys.argv else [2566,2583,2546,2408]
 bags=[152.65] if 'fresh' in sys.argv else [154.05,152.65]
 with ProcessPoolExecutor(4) as pool:
  data=list(pool.map(replay,product(seeds,bags,[189.2,190])))
 (HERE/('ridge_policy_fresh.json' if 'fresh' in sys.argv else 'ridge_policy.json')).write_text(json.dumps(data,ensure_ascii=False),'utf8')
 for bag,ines in product(bags,[189.2,190]):
  g=[x for x in data if x[1:3]==[bag,ines]]
  print(bag,ines,Counter(x[5] for x in g),sorted(g,key=lambda r:-r[3])[:4])
