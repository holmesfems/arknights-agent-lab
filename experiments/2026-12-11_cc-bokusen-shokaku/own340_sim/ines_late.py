from own340_sim.ines_upper import *
def check(i):
 s=anchor249(i)
 basecase=route(s,0,0,False)
 # Isolate the effect of a different beacon on the same late board.
 p=move(s,[dep(248.6,INES,(3,0)),skill(252.3,TRAG),ret(254.8,INES),m(254.9)]+late(0,264.3),290,lambda a:a.stock_sp.add(MANTRA))
 r=dict(i=i,control=basecase)
 if p.t<290 or p.errors:return r
 def swap(a):
  a.beacon=(0,3)
  a.shadow={(0,3),(1,3),(2,3)}
 for k in ['new','direct','same']:
  tail=[a for a in late(0,264.3) if a['t']>290 and (k!='direct' or a.get('name')!=INES)]
  g=move(p,tail,450,swap if k!='same' else None)
  r[k]=dict(t=g.t,win=g.victory(),leak=g.leaks,err=g.errors,hits=[x['target'] for x in g.log if x['t']==301 and x.get('source')==INES and x['event']=='hit'],ops=[(x['action']['t'],x['before']['dp'],x['after']['dp']) for x in g.actions if x['action']['t']>=291])
 return r
if __name__=='__main__':
 from multiprocessing import Pool
 ids=[a['i'] for a in json.loads((OUT/'ines249.json').read_text(encoding='utf8')) if 'top' in a]
 with Pool(2) as pool:rows=pool.map(check,ids,chunksize=2)
 (OUT/'ines_late.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
