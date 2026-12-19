from ines117 import *
def guard(h,t):
    return more(h,[dict(t=t,op='deploy',name='バグパイプ',pos=[3,0],facing='up')])
def protect(h,t=297):
    return more(h,[dict(t=295.5,op='retreat',name='イネス'),dict(t=t,op='skill',name='マゼラン',slot=1),dict(t=315.3,op='skill',name='トラゴーディア',slot=3)])
def search(mag):
    b=ines(prior(mid(mag),None),282.15,(5,0))
    if b.run(500,pause=282.7)!=b:return []
    out=[]
    for p in (None,(4,3),(3,3),(3,2),(4,2),(7,3)):
        h=place(b,[(282.9,p)] if p else [])
        if h.run(500,pause=287)!=h:continue
        for r in (None,(4,3),(3,3),(3,2),(4,2),(7,3),(3,1)):
            c=place(h,[(287.2,r)] if r else [])
            if c.run(500,pause=291.7)!=c:continue
            for t in (291.9,292.5,293.1,293.7,294.3):
                z=protect(guard(c,t),max(296.5,mag+45.3))
                z.run(500,pause=370)
                if z.errors and z.t<295:continue
                out.append([mag,p,r,t,z.t,z.kills,z.errors[0]['reason'] if z.errors else z.leaks[0]['id'] if z.leaks else 'ok',[(x['name'],x['t']) for x in z.deaths if x['t']>285 and '@' not in x['name']]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(search,(249,250,251,252,253,254,255,256)),[])
    (HERE/'guard117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(len(data),Counter(r[6] for r in data))
    print(sorted(data,key=lambda x:(-x[4],-x[5]))[:4])
