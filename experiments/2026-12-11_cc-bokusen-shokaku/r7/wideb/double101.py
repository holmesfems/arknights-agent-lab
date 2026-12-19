from again100 import *
def replay101(seed):
 a=chart100()
 b=replay82(sorted(a,key=lambda e:e['t']),seed)
 b.shape='tile'
 if b.run(500,pause=158)!=b:return
 c=b.fork(dict(b.plan,events=again(a,171)))
 if c.run(500,pause=161)!=c:return
 for e in c.enemies.values():diagonal(e)
 c.shadow=c.shadow-c.units['イネス']['area']
 c.cfg=dict(c.cfg,coin_radius=4,coin_projectile=.4)
 if c.run(500,pause=179)==c:return c

def batch(seed):
    c=replay101(seed)
    if c is None:return []
    out=[]
    for pos in [(7,1),(7,2),(8,2),(8,0)]:
        for t in (193,196,199):
            for stone in (True,False):
                a=chart100()
                a[48]=dict(a[48],pos=list(pos))
                a[55]=dict(a[55],t=t)
                if not stone:a[52]=dict(a[52],pos=[9,5])
                q=again(a,171)
                d=c.fork(dict(c.plan,events=q))
                d.run(500,pause=232)
                out.append([seed,(pos,t,stone),round(d.t,3),d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',
                        [(round(e['t'],3),e['id'],e['target']) for e in d.log if e['event']=='coin' and e['t']>178]])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3116,3132)),[])
    (HERE/'double101.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    scores=[]
    for k in set(r[1] for r in data):
        g=[r for r in data if r[1]==k]
        scores.append((sum(sum(i==41 and n.startswith('ドローン') for t,i,n in x[4])>=2 for x in g),[sum(x[2]>t for x in g) for t in (230,220,215,210,200)],k,Counter(x[3] for x in g).most_common(3)))
    for row in sorted(scores,reverse=True)[:10]:print(row)
