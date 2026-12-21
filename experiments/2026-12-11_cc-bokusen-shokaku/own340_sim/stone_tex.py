from own340_sim.stone10 import *
from multiprocessing import Pool
def compare(i):
 s=early(i,False)
 ev=[a for a in v['events'] if 238.6<a['t']<=246.7]
 ev.insert(1,stone(238.64,3,0))
 def fix(a):
  a.dp=18
  a.stock_sp.update(['テキサス',MANTRA])
 q=move(s,ev,246.7,fix)
 out={}
 if q.leaks or q.errors:return out
 for x in [0,1,2,3]:
  seq=([stone(246.7333333,x,0)] if x else [])+[dict(a,t=247.78) if a['t']==247.99 else a for a in v['events'] if 246.7<a['t']<=248.2]
  d=move(q,seq,249)
  rr=report(end10(d))
  rr['dp']=q.dp
  out[str(x)]=rr
 return out
if __name__=='__main__':
 a=json.loads((OUT/'stone10_alt.json').read_text(encoding='utf8'))
 ids=[int(i) for i,x in a.items() if x['A1c']['t']>246.7]
 with Pool(6,initializer=init) as pool:res=dict(zip(ids,pool.map(compare,ids)))
 (OUT/'stone_tex.json').write_text(json.dumps(res,ensure_ascii=False),encoding='utf8')
