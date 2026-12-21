from own340_sim.writer_timing import *
def run(i):
 b=sim16(p,i,125,ObservedLane)
 if b.t<125 or b.errors or b.leaks:return [i,b.t,{}]
 out={}
 for t in (129.97,131.83):
  ev=[dict(a,t=t) if j==51 else a for j,a in enumerate(p['events'][:59]) if j!=53 or t<130]
  d=fork34(b,dict(p,events=ev),142.38)
  out[t]=[row(d)[:6],[(x['t'],x['event'],x.get('name'))for x in d.log if x['t']>=130 and x['event'] in ('wait','skip','deploy') and x.get('name') in ('テキサス','イネス')]]
 return [i,b.t,out]
if __name__=='__main__':
 with Pool(6) as pool:res=pool.map(run,range(108524,108608))
 (OUT/'writer_prefix.json').write_text(json.dumps(res,ensure_ascii=False),encoding='utf8')
