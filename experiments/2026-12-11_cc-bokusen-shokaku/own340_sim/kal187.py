from own340_sim.stone187_raw import *
def setup2():
 global q2
 s=put(-1,1)
 ev=[dict(a,t=193.1)for a in p0['events'] if a['t']==191.08]
 q2=move(s,ev,193.2)
 assert 'ケルシー・エスペランタ' in q2.units
def one(i):
 ev=[a for a in p0['events'] if 193.2<a['t']<=238.5]
 ev=[dict(a,t={204.59:204.6,210:209.7,223.71:223.85}.get(a['t'],a['t'])) for a in ev]
 s=move(q2,ev,238.6,lambda a:a.rng.seed(i))
 out={}
 for k in ['silver','one','tex','extra']:
  d=s
  if not s.errors and not s.leaks:
   tail=[dict(a,t=247.78) if a['t']==247.99 else a for a in v['events'] if 238.6<a['t']<=248.2]
   if k in ('silver','extra'):tail.insert(1,stone(238.64,3,0))
   if k=='tex':tail.append(stone(246.7333333,2,0))
   def fix(a):
    if k=='extra':a.dp=18
    a.stock_sp.update(['テキサス',MANTRA])
   d=move(s,sorted(tail,key=lambda a:a['t']),249,fix)
   if not d.errors and not d.leaks:d=end10(d)
  rr=report(d)
  out[k]=[d.t,d.victory(),rr['ops'],rr['leak'],rr['err'],rr['stones'],rr['dead'],[x['t']for x in d.log if x['event']=='skill' and x.get('name')=='ケルシー・エスペランタ' and x['t']>200], [j for j in [42,43,44] if j in s.enemies]]
 return out
if __name__=='__main__':
 with Pool(6,initializer=setup2) as pool:
  r={}
  for i,o in enumerate(pool.imap(one,range(22000,22100)),22000):
   r[i]=o
   if len(r)%10==0:(OUT/'kal187.json').write_text(json.dumps(r,ensure_ascii=False),encoding='utf8')
