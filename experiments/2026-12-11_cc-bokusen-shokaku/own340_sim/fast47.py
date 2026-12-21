from own340_sim.bag47 import *
def ops(x,early=True,late=True):
    seq=tail(5 if x==2 else 1,late,True)
    tt=[280.,335.,390.] if early else [290.1,345.1]
    return sorted(([stone(267,2)] if x==2 else [])+[a for a in seq if a.get('name')!='イーサン']+[ethan(t) for t in tt],key=lambda a:a['t'])
def go(arg):
 i,x=arg
 ev=ops(x)
 d=fork34(z,dict(v,events=v['events']+ev),450,None if i is None else lambda a:a.rng.seed(i))
 return dict(seed=i,x=x,win=d.victory(),t=d.t,kills=d.kills,leaks=d.leaks,errors=d.errors,log=[a for a in d.log if a['t']>=267 and (a['event'] in ('skill','wait','skip','retreat','deploy') or a.get('trigger')==BAG)])
if __name__=='__main__':
 from multiprocessing import Pool
 from collections import Counter
 with Pool(3) as pool:
  rows=pool.map(go,[(i,x) for x in [-1,2] for i in [None,*range(3000,3032)]])
 (OUT/'fast47.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 print(Counter((r['x'],r['t']>=290,r['win']) for r in rows))
 print([(r['x'],r['t'],r['leaks'],r['errors']) for r in rows if r['seed']==None])
