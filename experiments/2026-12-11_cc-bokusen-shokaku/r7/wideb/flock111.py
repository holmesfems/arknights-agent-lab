from birds111 import *
def flock(t,u,v):
    q=adjust(t,(0,3))
    times={196.1:u,200.8:v,204.95:v+4.1,209.1:v+8.2,213.3:v+12.3,217.5:v+16.4,221.7:v+20.5,225.9:v+24.6,230.1:v+28.7,234.3:v+32.8}
    return sorted([dict(e,t=round(times.get(e['t'],e['t']),4)) for e in q],key=lambda e:e['t'])
def batch(job):
    seed,mode,t=job
    b=cross(central(seed),change(t),mode)
    if b.run(500,pause=196)!=b:return []
    out=[]
    for u in (196.1,196.7,197.2,197.7,198.2,198.7):
        for v in (200.45,201.1,201.6,202.2,202.85,203.35):
            if v-u<4.09:continue
            d=b.fork(dict(b.plan,events=flock(t,u,v)));d.run(500,pause=275)
            out.append([job,(u,v),d.t,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else 'ok',d.kills,
             [e['name'] for e in d.deaths if e['t']>220 and '@' not in e['name']],d.dp])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,[(3143,'single',174.8),(3148,'base',174.8),(3142,'base',174.3),(3151,'base',174.3)]),[])
    (HERE/'flock111.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(sorted(data,key=lambda x:(-x[2],len(x[5]),-x[4]))[:6])
    print(Counter(r[3] for r in data))
