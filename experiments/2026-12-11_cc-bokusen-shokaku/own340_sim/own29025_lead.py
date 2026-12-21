from own340_sim.stone187_raw import *
def setup25():
 global anchors
 anchors=[]
 for first in [0,1]:
  core.z=line(-1,first)[0]
  anchors.append(early(108530,False))
def state(s):
 return [s.t,s.kills,s.dp,[(i,[round(y,3) for y in e['pos']],round(e['hp']),round(e['bind']-s.t,2) if e['bind']>s.t else 0) for i,e in s.enemies.items() if i in (41,55,30,60,19)], [u['pos'] for n,u in s.units.items() if '檻' in n]]
def trial25(i):
 out={}
 for k,idx,second,shift in [('lead',0,False,.8),('film',0,False,.8),('pair',1,True,.8)]:
  if trials[str(i)]['film' if k=='lead' else k][0][-1][0]<255.5:continue
  ev=[dict(a,t=247.78) if a['t']==247.99 else a for a in v['events'] if 238.6<a['t']<=248.2]
  if second:ev.insert(1,stone(238.64,3,0))
  ev+=[dict(remove(249.17),pos=[3,0]),dep(249.2,INES,(3,0)),skill(252.3,TRAG),ret(255.5,INES),m(255.6),skill(261.8,MANTRA)]
  def fix(a):
   a.rng.seed(i)
   a.stock_sp.update(['テキサス',MANTRA])
   e=a.enemies[41]
   if shift:
    e['pos']=(e['pos'][0]-shift,0.)
    e['remaining']+=shift
    if e['_path'][-1][1]==(2,0):e['_path'].append(('MOVE',(1,0),None))
  def lead(a):
   e=a.enemies[41]
   e['pos']=(4.,-.55)
   e['remaining']=.45
   e['_path']=[('MOVE',(4,-1),9)]
  s=anchors[idx]
  frames=[]
  for t in (246.4,249.1,255.5,260,264.5,270):
   s=move(s,[e for e in ev if e['t']>s.t],t,fix if not frames else lead if k=="lead" and t==260 else None)
   frames.append(state(s))
   if s.errors or s.leaks:break
  out[k]=[frames,s.leaks,s.errors,[(x['t'],x['event'],x.get('id'),x.get('pos'))for x in s.log if x['t']>238 and x.get('id')==41 and x['event'] in ('bind','slow','kill')],[(x['action']['t'],x['before']['dp'],x['after']['dp']) for x in s.actions if x['action']['t']>=246]]
 return out
trials=json.loads((OUT/'own29025.json').read_text(encoding='utf8'))
if __name__=='__main__':
 with Pool(6,initializer=setup25) as pool:
  r={}
  for i,o in enumerate(pool.imap(trial25,range(31000,31100)),31000):
   r[i]=o
   if len(r)%10==0:(OUT/'own29025_lead.json').write_text(json.dumps(r,ensure_ascii=False),encoding='utf8')
