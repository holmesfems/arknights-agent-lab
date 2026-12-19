from audit117 import *
N=json.loads((HERE/'natural_plan117.json').read_text('utf8'))
def job(mode):
    b=WaitStone(N);b.interval_f=9;b.shape='tile'
    if b.run(500,pause=139)!=b:return []
    if mode&1:b=branch(b,21,False)
    if b.run(500,pause=147)!=b:return []
    out=[]
    for t in (150.65,151,151.3,151.5,151.7,151.73,151.75):
        a=[dict(e,t=t) if e['t']==150.65 else dict(e,t=min(152.4,t+.78)) if e['t']==152.4 else e for e in N['events']]
        h=b.fork(dict(b.plan,events=a))
        if h.run(500,pause=161)!=h:continue
        if mode&2:
            for e in h.enemies.values():diagonal(e)
        if mode&4:h.shadow=h.shadow-h.units['イネス']['area']
        out.append([mode,t]+report(h))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(job,range(8)),[])
    (HERE/'raw117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print([max([x for x in data if x[0]==i],key=lambda x:x[2],default=None) for i in range(8)])
