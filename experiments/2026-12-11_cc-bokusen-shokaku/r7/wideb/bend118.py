"""Test the upper lane in runs where #39 is still alive at 226 s."""
from audit117 import *
def edit(b,changes):
    events=[]
    for e in b.plan['events']:
        if e['t'] in changes:
            t,pos=changes[e['t']]
            e=dict(e,t=t)
            if pos:e['pos']=list(pos)
        events.append(e)
    return b.fork(dict(b.plan,events=sorted(events,key=lambda e:e['t'])))
def scan(seed):
    b=replay(seed)
    if not b or b.leaks or b.errors:return []
    if b.run(500,pause=222.3)!=b:return []
    data=[]
    for p in ((9,5),(3,3),(3,2),(4,3),(3,0),(5,0)):
        a=edit(b,{222.4:(222.4,p)})
        if a.run(500,pause=226.5)!=a:continue
        for q in ((9,5),(3,3),(3,2),(4,3),(3,0),(5,0)):
            c=edit(a,{226.6:(226.6,q)})
            if c.run(500,pause=230.7)!=c:continue
            for r in ((9,5),(3,3),(3,2),(3,1),(3,0),(5,0)):
                d=edit(c,{230.8:(230.8,r)})
                if d.run(500,pause=234.9)!=d:continue
                for s in ((9,5),(3,3),(3,2),(3,1),(3,0),(5,0)):
                    h=edit(d,{235:(235,s)})
                    h.run(500,pause=264)
                    if h.errors:continue
                    data.append([seed,p,q,r,s,h.t,h.kills,h.leaks[0]['id'] if h.leaks else 'ok'])
    return data
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,[3305,3315,3341,3185]),[])
    (HERE/'bend118.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter((x[0],x[-1]) for x in data))
    print(sorted([x for x in data if x[0]==3305],key=lambda r:-r[5])[:4])
