from bend118 import *
def narrow(b):
    return edit(b,{192:(190,(9,4)),196.1:(196.3,(9,3)),218.2:(218.3,None),222.4:(222.4,None),226.6:(226.48,None),230.8:(230.55,(9,3)),239.2:(239.2,(5,0))})
def tail(h,t,mag,m):
    d=edit(h,{245:(t,None),251:(mag,None),262.7:(m,None),296.5:(max(mag+45.2,296.5),None),341.7:(max(mag+90.4,341.7),None),345:(max(345,m+80.2),None)})
    return more(d,[dict(t=280,op='device',value='RemoveStone',pos=[5,0])])
def scan(seed):
    b=replay(seed)
    h=narrow(b)
    if h.run(500,pause=243.75)!=h:return [[seed,None,None,None]+report(h)]
    data=[]
    for t in (243.8,244,244.2,244.4,244.6,244.8):
        d=edit(h,{245:(t,None)})
        if d.run(500,pause=249)!=d:continue
        for mag in (249,250,251,252,253,254):
            c=edit(d,{251:(mag,None)})
            if c.run(500,pause=262.6)!=c:continue
            for m in (262.7,264,266,268,270):
                z=tail(c,t,mag,m)
                data.append([seed,t,mag,m]+report(z))
    return data
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,[3305,3315,3341,3394]),[])
    (HERE/'narrow118.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(x[6] for x in data))
    print(sorted(data,key=lambda r:-r[4])[:4])
