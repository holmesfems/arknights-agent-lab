from fixed110 import *
def change(t):
    return sorted([dict(e,t=t) if e['t']==174.3 else e for e in line(167.1,189,191.7)],key=lambda e:e['t'])
def batch(seed):
    c=central(seed)
    if not c:return []
    out=[]
    for mode in ('single','base'):
        b=cross(c,change(174.3),mode)
        if b.run(500,pause=174)!=b:continue
        if any(not x['ok'] for x in b.checks if x['t']>=154):continue
        for t in (174.3,174.8,175.3,175.8,176.3,177,178,179):
            q=change(t);d=b.fork(dict(b.plan,events=q))
            d.run(500,pause=245)
            out.append([seed,(mode,t),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,
                next((x['t'] for x in d.log if x.get('id')==28 and x['event']=='kill'),None)])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3140,3156)),[])
    (HERE/'trap110.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for k in sorted(set(r[1] for r in data)):
        g=[r for r in data if r[1]==k]
        print(k,len(g),[sum(x[2]>t for x in g) for t in (185,210,230,240)],sum(bool(x[5]) for x in g),Counter(x[3] for x in g).most_common(2))
