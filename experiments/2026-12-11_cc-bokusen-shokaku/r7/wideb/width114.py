"""Post-158 local sensitivity. Do not refit the earlier flock."""
from search112 import *
def configs():
    for radius in (.4,.5,.6,.7):
        for cap,pair in ((0,0),(1,0),(0,.25),(1,.5)):
            yield (radius,cap,pair)
def branches(seed,control):
    q=inputs((7,0)) if control else times(174.65,188,191.7)
    b=replay82(q,seed);b.shape='tile'
    if b.run(500,pause=158)!=b:return
    for k in configs():
        r,cap,pair=k
        c=b.fork(dict(b.plan,events=q))
        c.cfg=dict(c.cfg,line_radius=r,slow_cap=cap,ground_pair=pair)
        if c.run(500,pause=161)!=c:continue
        for e in c.enemies.values():diagonal(e)
        c.shadow=c.shadow-c.units['イネス']['area']
        if c.run(500,pause=166)!=c:continue
        for chart in ([102] if control else [109,113]):
            events=q if chart!=109 else keep(154.15)
            d=c.fork(dict(c.plan,events=events))
            d.run(500,pause=186 if control else 175)
            if d.errors or d.pending_stones or any(not x['ok'] for x in d.checks if x['t']>159):continue
            rocks=[e['pos'] for e in d.log if e['event']=='stone' and 166.6<e['t']<171.8]
            if chart==113 and ((3,2) not in rocks or (3,3) in rocks):continue
            yield [seed,chart,k,round(d.t,3),d.leaks[0]['id'] if d.leaks else 'ok',d.kills]
def batch(seed):return list(branches(seed,False))+list(branches(seed,True))
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3180,3192)),[])
    (HERE/'width114.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for k in configs():
        print(k,[(len(g),sum(abs(x[3]-target)<.8 if i!=102 else x[3]>185 for x in g),min([x[3] for x in g],default=0)) for i,target in [(109,171),(113,171.8),(102,186)] for g in [[x for x in data if x[1]==i and x[2]==k]]])
