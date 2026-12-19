"""Shift the four cage casts early enough for the 243 s exit."""
from bend118 import *
def earlier(t,u,v,w=242.8):
    new={33.25:t,103.39:u,173.69:v,245:w}
    return dict(P,events=sorted([dict(e,t=new.get(e['t'],e['t'])) for e in P['events']],key=lambda x:x['t']))
def scan(seed):
    data=[]
    for j in range(315,329):
        t=j/10
        q=earlier(t,t+70.2,t+140.4,t+210.6)
        b=replay(seed,q)
        if not b or b.errors or b.leaks:
            data.append([seed,t,None]+report(b));continue
        if b.run(500,pause=171)!=b:
            data.append([seed,t,None]+report(b));continue
        for v in (172,172.2,172.4,172.6,172.8,173,173.2):
            if v<t+140.35:continue
            c=edit(b,{t+140.4:(v,None),t+210.6:(v+70.2,None)})
            data.append([seed,t,v]+report(c))
    return data
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,[3305,3315,3341,3185]),[])
    (HERE/'cadence118.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(x[5] for x in data))
    print(sorted(data,key=lambda x:-x[3])[:6])
