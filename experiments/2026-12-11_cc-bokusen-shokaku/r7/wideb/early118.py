from bend118 import *
def scan(seed):
    b=replay(seed)
    if not b or b.leaks or b.errors:return []
    if b.run(500,pause=230.7)!=b:return []
    data=[]
    for p in ((3,2),(3,3),(9,5)):
        c=edit(b,{230.8:(230.8,p),235:(235,(5,0))})
        if c.run(500,pause=243.75)!=c:continue
        for j in range(0,11):
            t=round(243.8+.1*j,2)
            h=edit(c,{245:(t,None)})
            h.run(500,pause=250)
            if h.errors or h.leaks:continue
            for m in (249,250,251,252,253):
                if m<250:continue
                z=edit(h,{251:(m,None)})
                data.append([seed,p,t,m]+report(z))
    return data
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,[3305,3315,3341,3394]),[])
    (HERE/'early118.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter((x[0],x[6]) for x in data))
    print(sorted(data,key=lambda r:-r[4])[:3])
