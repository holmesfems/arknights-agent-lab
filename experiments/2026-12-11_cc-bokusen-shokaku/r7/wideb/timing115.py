from approach114 import *
def route(q,g,t):
    return [dict(e,t={159.6:g,164.6:t,174.65:174.25}.get(e['t'],e['t'])) for e in q]
def batch(seed):
    b=open_run(114,seed,True)
    if not b or b.errors or b.leaks or b.run(500,pause=159.5)!=b:return []
    out=[]
    for delta in (0,.4):
        for g in (159.6,160.2):
            q=route(recorded(114),g,164.6)
            d=b.fork(dict(b.plan,events=q));project(d,delta)
            if d.run(500,pause=161)!=d:continue
            for e in d.enemies.values():diagonal(e)
            d.shadow=d.shadow-d.units['イネス']['area']
            if d.run(500,pause=164.5)!=d:continue
            for t in (164.6,165,165.4,165.8):
                p=route(recorded(114),g,t)
                c=d.fork(dict(d.plan,events=p));c.run(500,pause=187)
                if c.errors or c.pending_stones or any(not e['ok'] for e in c.checks if e['t']>=159):continue
                fires=[(e['t'],e['pos']) for e in c.log if e['event']=='stone' and 159<e['t']<174]
                if (3,2) not in [pos for _,pos in fires]:continue
                out.append([seed,(delta,g,t),round(c.t,3),c.leaks[0]['id'] if c.leaks else 'ok',c.kills,fires])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,range(3180,3196)),[])
    (HERE/'timing115.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for a in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==a]
        print(a,len(g),sum(abs(x[2]-173.4)<.6 for x in g),sum(x[2]>175 for x in g),sum(x[2]>186 for x in g),Counter(x[3] for x in g).most_common(2))
