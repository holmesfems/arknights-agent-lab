from recovery118 import *
def omit(b,ts):
    return b.fork(dict(b.plan,events=[e for e in b.plan['events'] if e['t'] not in ts]))
def scan(seed):
    data=[]
    g=json.loads((HERE/'top118.json').read_text('utf8'))
    b=replay(seed);b.run(500,pause=239)
    for s,t,mag,m,*rest in g:
        if s!=seed or rest[0]!=282.15:continue
        h=chart(b,t,mag,m)
        if h.run(500,pause=259)!=h:continue
        for drop in ((260,),(264.2,),(260,264.2)):
            d=omit(h,drop)
            if d.run(500,pause=282)!=d:continue
            for i in (282.15,283.5,285.5):
                z=after(d,i)
                data.append([seed,t,mag,m,drop,i]+report(z))
    return data
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(scan,[3315,3341,3394]),[])
    (HERE/'omit118.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(x[8] for x in data))
    print(sorted(data,key=lambda r:-r[6])[:4])
