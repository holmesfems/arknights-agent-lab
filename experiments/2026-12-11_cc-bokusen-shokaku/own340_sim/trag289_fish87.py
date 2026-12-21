from own340_sim.trag289 import *
def initfish():
 global q
 d=make(30178);d.dp=9
 q=move(d,order(252.3),278.9,lambda a:a.rng.seed(46087))
def probe(i):
 a=move(q,[e for e in order(252.3) if e['t']>278.9],294.0,lambda a:a.rng.seed(i))
 return [i,a.t,a.kills,a.leaks,[(x['t'],x['event'],x.get('pos')) for x in a.log if x['t']>275 and x.get('id')==34 and x['event'] in ('kill','burst','bind','slow')]]
if __name__=='__main__':
 with Pool(6,initializer=initfish) as p,(OUT/'trag289fish87.jsonl').open('w',encoding='utf8') as f:
  for r in p.imap(probe,range(49000,49300)):print(json.dumps(r,ensure_ascii=False),file=f,flush=True)
