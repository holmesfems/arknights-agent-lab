from air110 import *
def adjust(t,top):
    q=[e for e in change(t) if e['t']<200]
    a=chart100()
    times=[200.8,204.95,209.1,213.3,217.5,221.7,225.9,230.1,234.3]
    ps=[(9,5)]*6+[(3,0),(3,2),(0,2)]
    for n in top:ps[n]=(7,0) if n>=3 else (8,0)
    q+= [e for e in change(t) if e['t']>=200 and e.get('value')!='Stone']
    return stones(q,list(zip(times,ps)))+[dict(a[47],t=t+70.3),dict(a[55],t=248)]
def batch(job):
    seed,mode,t=job
    b=cross(central(seed),change(t),mode)
    if b.run(500,pause=200)!=b:return []
    out=[]
    for top in [(),(0,),(1,),(2,),(3,),(0,3),(1,3),(2,3),(0,4),(1,4),(2,4)]:
        s=adjust(t,top)
        d=b.fork(dict(b.plan,events=s));d.run(500,pause=268)
        out.append([job,top,d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,
             [e['name'] for e in d.deaths if e['t']>220 and '@' not in e['name']],d.dp])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,[(3143,'single',174.8),(3148,'base',174.8),(3142,'base',174.3),(3151,'base',174.3)]),[])
    (HERE/'birds111.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(sorted(data,key=lambda x:(-x[2],len(x[5]),-x[4]))[:6])
    print(Counter(r[3] for r in data))
