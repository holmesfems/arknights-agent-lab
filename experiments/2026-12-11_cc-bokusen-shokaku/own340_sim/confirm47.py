from own340_sim.sweep47 import *
if __name__=='__main__':
 from multiprocessing import Pool
 from collections import Counter
 ev=finish(322.3,341.9,True)
 v=dict(q,events=[a for a in q['events'] if a['t']<=290]+ev)
 d=fork34(c,v,450,adjust)
 print(d.t,d.kills,d.victory(),[(x['t'],x.get('name'),x['event']) for x in d.log if x['t']>290 and x['event'] in ('skill','wait','skip')])
 with Pool(3) as pool:
  rows=pool.map(test,[(i,322.3,299) for i in range(1020,1100)])
 rows+=[x for x in json.loads((OUT/'sweep47.json').read_text(encoding='utf8')) if x[0]!=None and x[2]==299]
 print(Counter('win' if a[3] else a[6][0]['id'] if a[6] else 'error' for a in rows))
 print([r[:6] for r in rows if r[3]])
 (OUT/'confirm47.json').write_text(json.dumps(dict(ops=ev,kills=d.kills,end=d.t,win=d.victory(),log=[x for x in d.log if x['t']>=290 and x['event'] in ('wait','skip','kill','death','retreat','skill','deploy')],trials=rows),ensure_ascii=False,indent=1),encoding='utf8')
