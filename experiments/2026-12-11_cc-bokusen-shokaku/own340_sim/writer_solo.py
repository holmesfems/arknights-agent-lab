from own340_sim.writer_timing import *
def init():
 global b
 b=sim16(p,108602,129.5,ObservedLane)
def go(k):
 t,seed,m,u=k
 ch={52:dict(t=m),54:dict(t=u),55:dict(t=136.3),56:dict(t=136.3),57:dict(t=138.01),58:dict(t=140.27)}
 if t:ch[51]=dict(t=t)
 d=test(b,(53,) if t else (),ch,seed)
 r=dict(k=k,result=row(d)[:6],hp=[(x['t'],x['target']) for x in d.log if x['event']=='hit' and x['hp']==0 and x['t']>138],pick=[x['amount'] for x in d.log if x['event']=='pick' and x['t']>130],ops=[(x['t'],x['event'],x.get('name'))for x in d.log if x['t']>=130 and x['event'] in ('wait','skip','deploy') and x.get('name') in ('テキサス','イネス')])
 if d.kills==23 and not any(r['result'][1:4]):
  at=max(140.45,max([e[0] for e in r['hp']]+[140.27]))+.25
  ev=[a for a in d.plan['events']]+[dict(a,t=max(a['t'],at)) for a in p['events'][59:] if a['t']<=165]
  prefix=dict(p,events=[a for a in ev if a['t']<=140.27])
  q=fork34(b,prefix,140.3,lambda a:a.rng.seed(seed))
  g=fork34(q,dict(p,events=ev),165)
  r['tail']=[g.t,g.errors,g.leaks,[(x['t'],x['event'],x.get('name'))for x in g.log if x['t']>140 and x['event'] in ('skill','deploy','death','wait','skip') and '@' not in x.get('name','')]]
 return r
if __name__=='__main__':
 keys=[(round(t/100,2),i,m,134.48) for t in [0,*range(13140,13221,5)] for i in (0,22) for m in (133.7,133.81)]
 with Pool(5,initializer=init) as pool:res=pool.map(go,keys)
 (OUT/'writer_solo.json').write_text(json.dumps(res,ensure_ascii=False),encoding='utf8')
