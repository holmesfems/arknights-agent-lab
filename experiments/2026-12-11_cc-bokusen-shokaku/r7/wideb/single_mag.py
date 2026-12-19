from single_late import *
def compare(seed):
    b=opening(seed)
    if b.leaks or b.errors or b.run(500,pause=189)!=b:return []
    out=[]
    for it in (189.2,189.65,189.95):
        a=[dict(e,t=it) if i==50 else e for i,e in enumerate(b.plan['events'])]
        c=b.fork(dict(b.plan,events=a))
        if c.run(500,pause=198.1)!=c:continue
        for mag in (198.2,198.7,198.9,202.5):
            q=sorted([dict(e,t=mag) if i==55 else e for i,e in enumerate(a)],key=lambda e:e['t'])
            d=c.fork(dict(c.plan,events=q))
            d.run(500,pause=294.3)
            out.append([seed,it,mag,d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
    return out
if __name__=='__main__':
    rows=json.loads((HERE/'single_late.json').read_text('utf8'))
    seeds=sorted({x[0] for x in rows if x[2]>210})
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(compare,seeds),[])
    (HERE/'single_mag.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(x[4] for x in data),sorted(data,key=lambda x:-x[3])[:8])
