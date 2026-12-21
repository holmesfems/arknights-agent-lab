from own340_sim.fishscreen import *
from functools import lru_cache
@lru_cache(None)
def board(cfg):
 return start(cfg) if cfg else z
def run(arg):
 key,cfg,stones,i=arg
 s=board(cfg)
 ev=[stone(t,x) for t,x in stones]+ops(2)[1:]
 d=fork34(s,dict(v,events=s.plan['events']+ev),450,lambda a:a.rng.seed(i))
 return dict(key=key,seed=i,t=d.t,win=d.victory(),kills=d.kills,leak=d.leaks[0]['id'] if d.leaks else None,err=d.errors[:1],slow=[a['t'] for a in d.log if a['t']>=264 and a['event']=='slow' and a.get('id')==30],waits=[(a['t'],a.get('name')) for a in d.log if a['t']>=264 and a['event'] in ('wait','skip')])
def batch(cases,ids,file):
 from multiprocessing import Pool
 with Pool(3) as pool:
  rows=pool.map(run,[(key,cfg,st,i) for key,(cfg,st) in cases.items() for i in ids],chunksize=3)
 (OUT/file).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for k in cases:
  xs=[a for a in rows if a['key']==k]
  print(k,[sum(a['t']>=t for a in xs) for t in (280,290,300,322)],sum(a['win'] for a in xs),Counter(a['leak'] for a in xs),sum(bool(a['err']) for a in xs),flush=True)
one=[(267,1)]
two=one+[(273.5,3)]
if __name__=='__main__':
 batch({'one':((),one),'two':((),two),'three':((),[(273.5,3)]),'early':((252.2,261.8,255.9),two),'sync':((252.2,261.8,261.8),two),'trag':((252.3,261.8,264),two)},range(3000,3016),'fishtrial.json')
