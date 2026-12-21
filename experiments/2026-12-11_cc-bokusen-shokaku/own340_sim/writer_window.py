from own340_sim.writer_timing import *
def init2():
 global prefix
 prefix=sim16(p,108602,129.5,ObservedLane)
def calc(k):
 t,u,ac,seed=k
 d=test(prefix,change={51:dict(t=t),52:dict(t=133.7),53:dict(t=u),54:dict(t=ac),55:dict(t=136.3),56:dict(t=136.3),57:dict(t=138.01),58:dict(t=140.27)},seed=seed)
 return [k,row(d)[:6],[(x['t'],x['target'])for x in d.log if x['event']=='hit' and x['hp']==0 and x['t']>138],[(x['t'],x['event'],x.get('name')) for x in d.log if x['t']>=130 and x['event'] in ('wait','skip','deploy') and x.get('name') in ('テキサス','イネス')]]
if __name__=='__main__':
 keys=[(round(t/100,2),round(u/100,2),round(u/100+.1,2),22) for t in range(13065,13141,5) for u in range(13490,13561,5) if u-t>=400]
 with Pool(5,initializer=init2) as pool: res=pool.map(calc,keys)
 (OUT/'writer_window.json').write_text(json.dumps(res,ensure_ascii=False),encoding='utf8')
