from top118 import *
def chart(b,t,mag,m):
    return edit(top(b,t),{251:(mag,None),262.7:(m,None),296.5:(max(296.5,mag+45.25),None),341.7:(max(341.7,mag+90.5),None),345:(max(345,m+80.2),None)})
def after(h,i):
    return edit(h,{282.15:(i,None),P['events'][77]['t']:(i+.4,None)})
def scan(seed):
    g=json.loads((HERE/'top118.json').read_text('utf8'))
    b=replay(seed);b.run(500,pause=239)
    data=[]
    for s,t,mag,m,*rest in g:
        if s!=seed or rest[0]!=282.15:continue
        h=chart(b,t,mag,m)
        if h.run(500,pause=282)!=h:continue
        for i in (283.5,284,284.5,285.5):
            z=after(h,i)
            data.append([seed,t,mag,m,i]+report(z))
    return data
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(scan,[3315,3341,3394]),[])
    (HERE/'recovery118.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(x[7] for x in data))
    print(sorted(data,key=lambda r:-r[5])[:3])
