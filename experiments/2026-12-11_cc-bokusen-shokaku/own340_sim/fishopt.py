from own340_sim.fishtrial import *
def sched(k):
 ev=ops(2)
 if k==1: times={301:298.8,317.5:313.7}
 elif k==2: times={301:298.8,304:302.5,306.4:303,317.5:312.2}
 elif k==3: times={301:298.8,304:303,306.4:303.4,317.5:314.5,342.8:322.5}
 elif k==4: times={301:298.8,304:303,306.4:303.4,317.5:314.5}
 else:times={}
 return sorted([dict(a,t=times.get(a['t'],a['t'])) for a in ev],key=lambda a:a['t'])
def test(args):
 cfg,k,i=args
 s=board(cfg)
 if s.t<264.1 or s.errors:return [cfg,k,i,s.t,False,s.leaks[:1],s.errors[:1],None,[]]
 d=fork34(s,dict(v,events=s.plan['events']+sched(k)),450,lambda a:a.rng.seed(i))
 return [cfg,k,i,d.t,d.victory(),d.leaks[:1],d.errors[:1],next((a['t'] for a in d.log if a['event']=='kill' and a['id']==30),None),[(a['t'],a.get('name')) for a in d.log if a['t']>=264 and a['event'] in ('wait','skip')]]
def sweep(cases,seeds,name):
 from multiprocessing import Pool
 with Pool(3) as pool: rows=pool.map(test,[(cfg,k,i) for cfg,k in cases for i in seeds],chunksize=4)
 (OUT/name).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for cfg,k in cases:
  r=[x for x in rows if x[0]==cfg and x[1]==k]
  print(cfg,k,sum(bool(x[7]) for x in r),[sum(x[3]>=t for x in r) for t in (290,310,322)],sum(x[4] for x in r),Counter(x[5][0]['id'] if x[5] else 'err' if x[6] else 'win' for x in r))
if __name__=='__main__':
 sweep([((252.3,261.8,264),k) for k in range(1,5)]+[((252.3,261.8,t),0) for t in (261.9,262.5,263,263.5,264.05)],range(3000,3010),'fishopt.json')
