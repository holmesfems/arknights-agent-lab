"""Keep one exposed drone at the top right when the coin carriers spawn."""
from early import P, WaitStone, HERE, json, ProcessPoolExecutor, product, Counter

def chart(spec):
    mag,dr,dt,start,count,mantra=spec
    a=[]
    for e in P['events']:
        t=e['t']
        if t==145:e=dict(e,t=mag)
        if t==161.3:e=dict(e,t=dt,pos=list(dr))
        if t in (162.7,166.8,182):continue
        if t==179.6:e=dict(e,t=round(dt+18.12,2),pos=[3,1])
        if t==188:e=dict(e,t=mantra)
        a.append(e)
    for j in range(count):
        a.append(dict(t=round(start+j*4.1,2),op='device',value='Stone',pos=[3,0],cost=2))
    return dict(P,events=sorted(a,key=lambda x:x['t']))

def batch(job):
    seed,specs=job
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    b.run(500,pause=141)
    rows=[]
    for spec in specs:
        c=b.fork(dict(chart(spec),seed=seed))
        r=c.run(500)
        rows.append((round(c.t,3),c.kills,len(c.units.keys() & c.load.keys()),
                     c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows

if __name__=='__main__':
    specs=[(m,d,t,s,n,188) for m,d,t,s,n in product([141.5,143,144.5,145,146,147,148,149],[(8,0),(7,1),(7,0)],[160,162,164.5,166],[160.4,161.6,162.8,164,165,166],[3,4]) if m+15.1<t and s+4.1*(n-1)<176]
    with ProcessPoolExecutor(8) as pool:
        rows=sum(pool.map(batch,[(136,specs[i:i+12]) for i in range(0,len(specs),12)]),[])
    print(len(rows),Counter(r[-1] for r in rows),max(rows,key=lambda x:x[0]))
    (HERE/'lure.json').write_text(json.dumps(sorted(zip(rows,specs),key=lambda x:x[0][0],reverse=True)),'utf8')
