"""Vary stealth and third drone on the top two coin suppression patterns."""
from coins import chart as stones, P, WaitStone, HERE, json, ProcessPoolExecutor, product, Counter

def chart(spec):
    ines,mag,drone,mantra,start,ret=spec
    p=stones((start,mag,[2,1,2,0,3,2,3] if start==192 else [0,0,2,2,3,2,3]))
    a=[]
    for e in p['events']:
        if e['t']==189.2:e=dict(e,t=ines)
        if e['t']==188:e=dict(e,t=mantra)
        if e['t']==221.1666667:continue
        a.append(e)
    if drone:a.append(dict(t=198,op='device',value='Drone',cost=3,pos=list(drone)))
    if ret:a.append(dict(t=round(ines+12.2,2),op='retreat',name='イネス'))
    return dict(p,events=sorted(a,key=lambda x:x['t']))

def batch(job):
    seed,specs=job
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    b.run(500,pause=181)
    rows=[]
    for spec in specs:
        c=b.fork(dict(chart(spec),seed=seed))
        r=c.run(500)
        tdeath=next((e['t'] for e in c.log if e['event']=='death' and e['name']=='トラゴーディア'),c.t)
        rows.append((round(c.t,3),c.kills,round(tdeath,3),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows

if __name__=='__main__':
    specs=list(product([189.2,191,193,195,197],[198.4,200,202],[(),(5,1),(6,0),(6,1),(3,2)],[186,188,190,192],[190,192],[0,1]))
    with ProcessPoolExecutor(9) as pool:
        rows=sum(pool.map(batch,[(136,specs[i:i+12]) for i in range(0,len(specs),12)]),[])
    result=sorted(zip(rows,specs),key=lambda x:(x[0][0],x[0][1]),reverse=True)
    print(len(rows),Counter(r[-1] for r in rows),result[0],max(result,key=lambda x:x[0][2]))
    (HERE/'cover.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
