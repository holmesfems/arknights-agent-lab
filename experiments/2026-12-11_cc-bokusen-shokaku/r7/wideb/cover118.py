from narrow118 import *
def scan(job):
    seed,t,mag,m=job
    h=tail(narrow(replay(seed)),t,mag,m)
    if h.run(500,pause=283)!=h:return []
    data=[]
    for j in range(2830,2881,3):
        for p in ((4,3),(3,2),(3,1),(3,3),(4,2)):
            d=edit(h,{287.2:(j/10,p)})
            if d.run(500,pause=291.9)!=d:continue
            for k in (292,292.5,293,293.5,294):
                z=edit(d,{294.3:(k,None)})
                r=report(z)
                if r[0]>295:data.append([job,j/10,p,k]+r)
    return data
if __name__=='__main__':
    prev=json.loads((HERE/'narrow118.json').read_text('utf8'))
    jobs=[x[:4] for x in prev if x[4]>296]
    print(jobs[:5],len(jobs),flush=True)
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,jobs),[])
    (HERE/'cover118.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(x[6] for x in data))
    print(sorted(data,key=lambda r:-r[4])[:3])
