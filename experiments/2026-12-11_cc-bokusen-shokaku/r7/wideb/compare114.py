from actual114 import *
def batch(job):
    k,seed=job
    b=open_run(k,seed,True)
    if not b or b.errors or b.leaks:return []
    out=[]
    for at in (158,161):
        d=b.fork(b.plan)
        if d.run(500,pause=at)!=d:continue
        for e in d.enemies.values():diagonal(e)
        d.shadow=d.shadow-d.units['イネス']['area']
        for radius,cap,pair in [(.7,0,0),(.5,0,0),(.5,0,.25),(.5,1,.5)]:
            c=d.fork(d.plan)
            c.cfg=dict(c.cfg,line_radius=radius,slow_cap=cap,ground_pair=pair)
            c.run(500,pause=186 if k==102 else 175)
            rocks=[x['pos'] for x in c.log if x['event']=='stone' and 166.6<x['t']<171.8]
            ok=not c.errors and not c.pending_stones and all(x['ok'] for x in c.checks if x['t']>159)
            if k==113:ok=ok and (3,2) in rocks and (3,3) not in rocks
            out.append([seed,k,(at,radius,cap,pair),round(c.t,3),c.leaks[0]['id'] if c.leaks else 'ok',c.kills,ok,len([e for e in c.log if e['event']=='coin' and e['id']==31])])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,[(k,s) for s in range(3180,3192) for k in (102,109,113)]),[])
    (HERE/'compare114.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter((r[1],r[-1]) for r in data))
    for a in sorted(set(x[2] for x in data)):
        print(a,[(len(g),sum(abs(x[3]-t)<.8 if k!=102 else x[3]>185 for x in g),min([x[3] for x in g],default=0)) for k,t in [(109,171),(113,171.8),(102,186)] for g in [[x for x in data if x[1]==k and x[2]==a and x[-2]]]])
