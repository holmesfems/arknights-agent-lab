from own340_sim.replay340 import *
from v2_sim import fork34
p=aligned_plan()
def test(b,skip=(),change=None,seed=0,end=142.38,tex=False):
 ev=[dict(a,**(change or {}).get(j,{})) for j,a in enumerate(p['events'][:59]) if j not in skip]
 if tex:ev.append(dict(t=tex,op='skill',name='テキサス',slot=2))
 d=fork34(b,dict(p,events=sorted(ev,key=lambda x:x['t'])),end,lambda a:a.rng.seed(seed))
 return d
def row(d):
 w=[e for e in d.visible() if '挟潮' in e['name']]
 return [d.kills,[(e['id'],round(e['hp']),[round(z,2) for z in e['pos']]) for e in w],d.errors[:1],d.leaks[:1],d.dp,[(x['t'],x['name']) for x in d.log if x['event']=='death' and x['t']>125 and '@' not in x['name']],[(x['t'],x['target'])for x in d.log if x['event']=='hit' and x.get('source')=='マントラ' and x['t']>=131 and x['target']==29]]

from multiprocessing import Pool
def init():
 global b
 b=sim16(p,108602,129.5,ObservedLane)
def grid(k):
 t,m,u=k
 a=test(b,change={51:dict(t=t),52:dict(t=m),53:dict(t=u),54:dict(t=round(u+.1,3))},seed=22)
 return [k,row(a),[(x['t'],x['id']) for x in a.log if x['event']=='slow' and x.get('id')==29]]
if __name__=='__main__':
 keys=[(t,m,u) for t in (129.8,129.87,129.94,130,130.07,130.2,130.4,130.6,130.8,131,131.2,131.5,132) for m in (133.7,133.81,134.1) for u in (134.32,134.39,134.45,134.7,135.2,135.7,136.1) if u>=t+4]
 with Pool(5,initializer=init) as pool: results=pool.map(grid,keys)
 (OUT/'writer_timing.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
