from double117 import *
def more(h,events):
    return h.fork(dict(h.plan,events=sorted(h.plan['events']+events,key=lambda x:x['t'])))
def mid(mag):
    b=start117();b.run(500,pause=174.5)
    h=two(retime(b,182.5),200.5,(7,1),(7,2),mag)
    return place(h,[(260,(7,3)),(264.2,(4,3))])
def prior(h,p):
    a=[dict(t=281.75,op='skill',name='クロージャ',slot=2)]
    if p:a.append(dict(t=255.2,op='device',value='Drone',pos=list(p),cost=3))
    return more(h,a)
def ines(h,t,pos):
    a=[dict(t=t,op='deploy',name='イネス',pos=list(pos),facing='left'),dict(t=t+.45,op='skill',name='イネス',slot=2)]
    return more(h,a)
def search(mag):
    b=mid(mag)
    if b.run(500,pause=255)!=b:return []
    out=[]
    for p in (None,(3,1),(4,2),(3,2),(5,2),(3,3)):
        h=prior(b,p)
        if h.run(500,pause=282)!=h:continue
        for t in (282.15,283.3,284.6,285.9):
            for pos in ((5,0),(4,0),(3,0),(3,1),(5,2),(3,2),(3,3)):
                z=ines(h,t,pos)
                z.run(500,pause=330)
                if z.errors:continue
                out.append([mag,p,t,pos,z.t,z.kills,z.leaks[0]['id'] if z.leaks else 'ok',[(x['name'],x['t']) for x in z.deaths if x['t']>270 and '@' not in x['name']]])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(search,(249,250,251,252,253,254,255,256)),[])
    (HERE/'ines117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(len(data),Counter(r[6] for r in data))
    print(sorted(data,key=lambda x:(-x[4],-x[5]))[:4])
