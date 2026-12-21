from own340_sim.fast47 import *
def trial280(i):
 rows=[]
 ev=ops(2)
 d=fork34(z,dict(v,events=v['events']+ev),322.3,lambda a:a.rng.seed(i))
 for late,bag in [(True,True),(True,False),(False,True)]:
  seq=[a for a in ops(2,True,late) if a['t']>322.3 and (bag or a.get('name')!=BAG)]
  g=play(d,seq,450) if d.t>=322.3 and not (d.leaks or d.errors) else d
  rows.append(dict(seed=i,late=late,bag=bag,t=g.t,win=g.victory(),kills=g.kills,leaks=g.leaks,errors=g.errors,attacks=g.stats[BAG]['attacks']-z.stats[BAG]['attacks'],log=[a for a in g.log if a['t']>=280 and (a['event'] in ('skill','wait','skip','retreat','deploy') or a.get('trigger')==BAG)]))
 return rows
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool:rows=sum(pool.map(trial280,range(3000,3100)),[])
 (OUT/'ready280.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 for l,bg in [(True,True),(True,False),(False,True)]:
  rr=[r for r in rows if r['late']==l and r['bag']==bg]
  print(l,bg,sum(r['t']>=290 for r in rr),sum(r['t']>=342.9 for r in rr),sum(r['win'] for r in rr),sum(bool(r['errors']) for r in rr),sum(any(a.get('trigger')==BAG for a in r['log']) for r in rr))
