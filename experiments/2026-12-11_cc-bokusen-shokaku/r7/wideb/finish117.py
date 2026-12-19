from guard117 import *
def core():
    return protect(guard(place(ines(prior(mid(251),None),282.15,(5,0)),[(287.2,(3,1))]),294.3),296.5)
def finish(h,mag=341.7,m=345,i=350):
    return more(ines(h,i,(5,0)),[dict(t=t,op='skill',name=n,slot=s) for t,n,s in [(mag,'マゼラン',1),(m,'マントラ',3),(352,'クロージャ',2)]])
def scan(m):
    b=core()
    if b.run(500,pause=340.1)!=b:return []
    out=[]
    for p in ((2,0),(3,3),(3,1),(3,2),None):
        h=place(b,[(340.3,p)] if p else [])
        if h.run(500,pause=341.6)!=h:continue
        for mag in (341.7,346,350):
            for i in (350,353,356):
                c=finish(h,mag,m,i)
                if c.run(500,pause=351.5)!=c:continue
                for r in ((3,0),(3,1),(3,2),(3,3),(2,0),None):
                    z=place(c,[(351.8,r)] if r else [])
                    res=z.run(500)
                    if z.errors:continue
                    out.append([m,p,mag,i,r,z.t,z.kills,z.leaks[0]['id'] if z.leaks else res['outcome']])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,(342.9,344,345,346,347,348,349,350)),[])
    (HERE/'finish117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(len(data),Counter(r[7] for r in data))
    print(sorted(data,key=lambda x:(-x[6],-x[5]))[:4])
