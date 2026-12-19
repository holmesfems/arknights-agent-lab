from birds111 import *
def route_exit(t,shift,p,r,y):
    a=adjust(t,(0,3))
    q=[dict(e,t=round(e['t']-shift,4)) if 213<=e['t']<=221.7 else e for e in a if e['t']<225 or e['t']>240]
    return stones(q,[(225.8-shift,p),(229.9-shift,(9,5)),(234-shift,r),(238.1-shift,y)])
def batch(job):
    seed,mode,t=job
    b=cross(central(seed),adjust(t,(0,3)),mode)
    if b.run(500,pause=212)!=b:return []
    out=[]
    for shift in (0,.1,-.3):
        for p in [(3,0),(3,1),(3,3)]:
            q=route_exit(t,shift,p,(3,0),(0,2))
            h=b.fork(dict(b.plan,events=q))
            if h.run(500,pause=233)!=h:continue
            for r in [(3,0),(3,1),(3,2),(3,3)]:
                for y in [(0,2),(3,0),(3,1),(3,3)]:
                    d=h.fork(dict(h.plan,events=route_exit(t,shift,p,r,y)));d.run(500,pause=272)
                    out.append([job,(shift,p,r,y),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,
                        [e['name'] for e in d.deaths if e['t']>220 and '@' not in e['name']],d.dp])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,[(3143,'single',174.8),(3148,'base',174.8),(3142,'base',174.3),(3151,'base',174.3)]),[])
    (HERE/'exit111.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(sorted(data,key=lambda x:(-x[2],len(x[5]),-x[4]))[:6])
    print(Counter(r[3] for r in data))
