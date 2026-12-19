"""Bait both final coin carriers twice and control the released fish."""
from fourth import chart as hold, WaitStone, HERE, json, ProcessPoolExecutor, product, Counter

def chart(spec):
    mag,mantra,dr,when,trag,stone=spec
    p=hold((225.5,(9,4),(3,0),(9,4),(3,1),(0,2),()))
    times={248.06:trag,248.22:mag,265.3:mantra}
    a=[dict(e,t=times.get(e['t'],e['t'])) for e in p['events']]
    for t,pos in [(218.25,(7,1)),(236.4,(7,2)),(when,dr)]:
        if pos:a.append(dict(t=t,op='device',cost=3,value='Drone',pos=list(pos)))
    if stone:a.append(dict(t=stone,op='device',cost=2,value='Stone',pos=[5,0]))
    a.append(dict(t=281.4,op='skill',name='クロージャ',slot=2))
    return dict(p,events=sorted(a,key=lambda e:e['t']))

def batch(job):
    seed,specs=job
    b=WaitStone(dict(chart(specs[0]),seed=seed));b.interval_f=9
    if b.run(500,pause=248)!=b:
        return [(round(b.t,3),b.kills,0,'prefix')]*len(specs)
    out=[]
    for spec in specs:
        c=b.fork(dict(chart(spec),seed=seed))
        r=c.run(500)
        alive=len(c.units.keys() & c.load.keys())
        out.append((round(c.t,3),c.kills,alive,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return out

if __name__=='__main__':
    specs=[s for s in product([249,251,253,255,257,259,261,263,265],[265.15,265.5,266,267,268,269,270],[(),(5,0),(3,1),(3,3)],[255,267.5],[248.06,248.15],[0,268]) if (s[2] or s[3]==255) and not(s[2]==(5,0) and s[-1])]
    with ProcessPoolExecutor(9) as pool:
        rows=sum(pool.map(batch,[(136,specs[i:i+32]) for i in range(0,len(specs),32)]),[])
        result=sorted(zip(rows,specs),key=lambda x:(x[0][0],x[0][1],x[0][2]),reverse=True)
        print(len(rows),Counter(r[-1] for r in rows),result[0],flush=True)
        (HERE/'final_train.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
        top=[s for _,s in result[:12]]
        checks=list(pool.map(batch,[(s,top) for s in range(368,392)]))
        (HERE/'final_check.json').write_text(json.dumps([top,checks],ensure_ascii=False),'utf8')
        print(Counter(r[-1] for row in checks for r in row),max(r[0] for row in checks for r in row))
