"""Preview A115 from the A114 opening, treating the cage release time as uncertain."""
from contact114 import *
def plan115(s,cash,t=165.5,m=188,i=191.7):
    a=recorded(114)
    changes={104:s,106.38:cash,164.6:t,174.65:round(s+.2+70,3),188:m,191.7:i}
    return sorted([dict(e,t=changes.get(e['t'],e['t'])) for e in a],key=lambda e:e['t'])
def batch(seed):
    b=WaitStone(start(dict(T,events=plan115(103.39,106.38)),seed,'launch').plan)
    b.interval_f=9;b.shape='tile'
    if b.run(500,pause=103)!=b:return []
    out=[]
    for s in (103.39,103.6,104):
        for cash in (106.38,109.7):
            q=plan115(s,cash)
            c=b.fork(dict(b.plan,events=q))
            c.run(500,pause=104.811)
            c.dp=16;c.rec.phase=461
            if not c.errors and c.run(500,pause=139)==c:
                c=branch(c,21,False)
                if c.run(500,pause=147)==c:
                    c=trial(c,150.65,152.44,3.97,.6,0,.18,1.13,resume=True,return_failure=True)
            if not c:continue
            if c.errors or c.leaks or c.run(500,pause=159.5)!=c:
                out.append([seed,(s,cash,-1),c.t,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'],c.kills]);continue
            for delta in (0,.4):
                d=c.fork(c.plan);project(d,delta)
                if d.run(500,pause=161)==d:
                    for e in d.enemies.values():diagonal(e)
                    d.shadow=d.shadow-d.units['イネス']['area']
                    d.cfg=dict(d.cfg,coin_radius=3.97,coin_projectile=.18)
                    d.run(500,pause=245)
                out.append([seed,(s,cash,delta),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,
                    [(e['t'],e['pos']) for e in d.log if e['event']=='stone' and 164<e['t']<174],all(x['ok'] for x in d.checks if x['t']>159)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3180,3196)),[])
    (HERE/'early115.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for a in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==a]
        print(a,len(g),[sum(x[2]>t and x[-1] for x in g) for t in (175,187,210,230)],Counter(x[3] for x in g).most_common(3))
