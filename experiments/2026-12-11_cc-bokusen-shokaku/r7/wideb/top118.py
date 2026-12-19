from bend118 import *
def top(b,t):
    h=edit(b,{239.2:(239.2,(5,0)),245:(t,None)})
    return more(place(h,[(243.4,(0,2))]),[dict(t=280,op='device',value='RemoveStone',pos=[5,0])])
def scan(seed):
    b=replay(seed)
    if not b or b.leaks or b.errors:return []
    if b.run(500,pause=239)!=b:return []
    out=[]
    for i in range(2438,2461,2):
        t=i/10
        d=top(b,t)
        if d.run(500,pause=248)!=d:continue
        for mag in (249,250,251,252,253,254):
            c=edit(d,{251:(mag,None)})
            if c.run(500,pause=262.6)!=c:continue
            for m in (262.7,264,266,268,270):
                h=edit(c,{262.7:(m,None)})
                out.append([seed,t,mag,m]+report(h))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,[3305,3315,3341,3394]),[])
    (HERE/'top118.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(x[6] for x in data))
    print(sorted(data,key=lambda r:-r[4])[:4])
