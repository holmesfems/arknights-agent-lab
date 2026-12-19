"""Branch from the new observed opening to screen #38 and #49 escape routes."""
from six_select import *
def batch(seed):
    a=chart(104.6,(6,2),(6,0),145,149.3)
    b=setup(a,seed,461)
    if b.run(500,pause=177)!=b:return []
    out=[]
    for cage,man in product([177,178,179],[182,185,188]):
        changes={178:cage,185:man}
        q=sorted([dict(e,t=changes.get(e['t'],e['t'])) for e in a],key=lambda e:e['t'])
        c=b.fork(dict(b.plan,events=q))
        if c.run(500,pause=197)!=c:continue
        for drone,mag in product([(6,1),(4,2),(5,3),(3,0)],[200,202.5,205]):
            w=[dict(e,pos=list(drone)) if e['t']==198 else dict(e,t=mag) if e['t']==202.5 else e for e in q]
            d=c.fork(dict(c.plan,events=sorted(w,key=lambda e:e['t'])))
            d.run(500,pause=260)
            out.append([[seed,cage,man,drone,mag],d.t,d.kills,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok'])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        data=sum(pool.map(batch,[2300,2302,2304,2310,2311,1791]),[])
    print(len(data),Counter(x[3] for x in data),sorted(data,key=lambda r:-r[1])[:4])
    (HERE/'six_middle.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
