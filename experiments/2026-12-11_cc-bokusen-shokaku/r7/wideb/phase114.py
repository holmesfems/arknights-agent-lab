"""Inspect Magellan pulse timing against observed central contact. No position edits."""
from actual114 import *
def batch(job):
    k,seed=job
    b=open_run(k,seed,True)
    if not b or b.errors or b.leaks:return []
    out=[]
    for phase in (-1.5,-1,-.5,0,.5,1,1.5):
        for overlap in (False,True):
            d=b.fork(b.plan)
            d.units['マゼラン']['pulse']+=phase
            if not overlap:d.shadow=d.shadow-d.units['イネス']['area']
            if d.run(500,pause=161)!=d:continue
            for e in d.enemies.values():diagonal(e)
            d.shadow=d.shadow-d.units['イネス']['area']
            d.run(500,pause=186 if k==102 else 175)
            if d.errors or d.pending_stones or any(not x['ok'] for x in d.checks if x['t']>159):continue
            rocks=[(x['t'],x['pos']) for x in d.log if x['event']=='stone' and 159<x['t']<171.8]
            out.append([seed,k,(phase,overlap),round(d.t,3),d.leaks[0]['id'] if d.leaks else 'ok',d.kills,rocks])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,[(k,s) for s in range(3180,3192) for k in (102,109,113)]),[])
    (HERE/'phase114.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for a in sorted(set(x[2] for x in data)):
        print(a,[(len(g),sum(abs(x[3]-t)<.8 if k!=102 else x[3]>185 for x in g),min([x[3] for x in g],default=0)) for k,t in [(109,171),(113,171.8),(102,186)] for g in [[x for x in data if x[1]==k and x[2]==a]]])
