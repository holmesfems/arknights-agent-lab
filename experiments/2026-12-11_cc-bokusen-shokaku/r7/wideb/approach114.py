"""Measure sensitivity to the observed upper lane position at placement.
Move only along the current segment, never past its endpoint. Diagnostic only.
"""
from compare114 import *
def project(b,delta):
    for e in b.enemies.values():
        x,y=e['pos']
        if abs(x-3)>.01 or not (0<y<1.8) or e['air']:continue
        path=e['_path']
        if not path or path[-1][1] not in ((3,1),(3,0)):continue
        move=min(delta,y)
        if path[-1][1]==(3,1) and y-move<=1:path.pop()
        e['pos']=(3.,y-move)
        e['remaining']-=move
def batch(job):
    k,seed=job
    b=open_run(k,seed,True)
    if not b or b.errors or b.leaks or b.run(500,pause=159.5)!=b:return []
    out=[]
    for delta in (0,.1,.2,.3,.4,.5,.6):
        d=b.fork(b.plan);project(d,delta)
        if d.run(500,pause=161)!=d:continue
        for e in d.enemies.values():diagonal(e)
        d.shadow=d.shadow-d.units['イネス']['area']
        for w in (.5,.7):
            c=d.fork(d.plan);c.cfg=dict(c.cfg,line_radius=w)
            c.run(500,pause=186 if k==102 else 175)
            rocks=[(x['t'],x['pos']) for x in c.log if x['event']=='stone' and 159<x['t']<171.8]
            if c.errors or c.pending_stones or not all(x['ok'] for x in c.checks if x['t']>159):continue
            if k==113 and [(3,2)]!=[pos for t,pos in rocks if pos in ((3,3),(3,2))]:continue
            out.append([seed,k,(delta,w),round(c.t,3),c.leaks[0]['id'] if c.leaks else 'ok',c.kills,rocks])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,[(k,s) for s in range(3180,3192) for k in (102,109,113)]),[])
    (HERE/'approach114.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for a in sorted(set(x[2] for x in data)):
        print(a,[(len(g),sum(abs(x[3]-t)<.8 if k!=102 else x[3]>185 for x in g),min([x[3] for x in g],default=0)) for k,t in [(109,171),(113,171.8),(102,186)] for g in [[x for x in data if x[1]==k and x[2]==a]]])
