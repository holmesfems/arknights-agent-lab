"""Early central Fortune using an earlier Magallan and a later Ines S2."""
from early import P, WaitStone, HERE, json, ProcessPoolExecutor, product, Counter

def chart(spec):
    bag,ines,ret,dr,mag,pos,stone,trag=spec
    times={50.63:48,56.84:54,79.02:82,88.64:88.29,120.56:116,
           145:mag,152.54:bag,153.35:bag+.8,156:ines,161.3:dr,
           162.7:stone,166.8:stone+4.1,174.1666667:trag}
    a=[]
    for e in P['events']:
        t=e['t']
        if t in (107.29,109.58,119.55,141.35,156.2,157.0666667,189.2,221.1666667):continue
        if t==161.3:e=dict(e,pos=list(pos))
        if t==179.6:e=dict(e,t=max(dr+18.15,179.6))
        a.append(dict(e,t=round(times.get(t,e['t']),3)))
    a.extend([dict(op='device',t=106.8,value='Knife',pos=[0,0],cost=20),
              dict(op='device',t=108.1,value='Fortune',pos=[3,1],cost=0)])
    if ret:
        a.append(dict(t=ines+ret,op='retreat',name='イネス'))
    else:
        a.append(dict(t=ines+1.1,op='skill',name='イネス',slot=2))
    return dict(P,events=sorted(a,key=lambda x:x['t']))

def batch(job):
    seed,specs=job
    b=WaitStone(dict(chart(specs[0]),seed=seed));b.interval_f=9
    b.run(500,pause=141)
    rows=[]
    for spec in specs:
        c=b.fork(dict(chart(spec),seed=seed))
        r=c.run(500)
        rows.append((round(c.t,3),c.kills,len(c.units.keys() & c.load.keys()),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows

if __name__=='__main__':
    specs=list(product([149,151.9],[152.95,153.6,154.15],[0,.85],[155.4,159,162],[141.5,145,148],[(3,1),(3,0),(6,0),(7,1)],[160.5,163],[174.1666667]))
    with ProcessPoolExecutor(9) as pool:
        rows=sum(pool.map(batch,[(136,specs[i:i+16]) for i in range(0,len(specs),16)]),[])
    result=sorted(zip(rows,specs),key=lambda x:(x[0][0],x[0][1]),reverse=True)
    print(len(rows),Counter(r[-1] for r in rows),result[0])
    (HERE/'fortune.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
