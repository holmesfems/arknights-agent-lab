from search112 import *
def batch(seed):
    q=times(174.65,188,191.7)
    b=replay82(q,seed);b.shape='tile'
    out=[]
    for t in (155.7,157,158,159,160,161):
        c=b.fork(dict(b.plan,events=q));c.run(500,pause=t)
        for e in c.enemies.values():diagonal(e)
        c.shadow=c.shadow-c.units['イネス']['area']
        c.run(500,pause=180)
        out.append([seed,t,c.t,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok',
            [(e['t'],e['pos']) for e in c.log if e['event']=='stone' and e['t']>159],
            all(x['ok'] for x in c.checks if x['t']>=159)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3180,3204)),[])
    (HERE/'shadow114.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for t in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==t and r[5] and r[4] and any(p==(3,2) for _,p in r[4])]
        print(t,len(g),sum(171<r[2]<172.5 for r in g),sorted(g,key=lambda e:abs(e[2]-171.8))[:1])
