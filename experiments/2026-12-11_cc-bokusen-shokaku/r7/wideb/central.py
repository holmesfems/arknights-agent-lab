"""Combine central Fortune and the 192s coin stall."""
from cover import chart as cover
from early import WaitStone, HERE, json, ProcessPoolExecutor, product, Counter
P=json.loads((HERE/'central.json').read_text('utf8'))

def chart(spec):
    dr,trag,mantra,mag,ines,pos=spec
    q=cover((ines,mag,pos,mantra,192,0))
    a=[dict(e,t=dr) if e['t']==167 else dict(e,t=trag) if e['t']==174.166667 else e for e in P['events'] if e['t']<185]
    a.extend(dict(e,t=round(dr+18.2,3)) if e['t']==179.6 else e for e in q['events'] if e['t']>=179.6)
    return dict(P,events=sorted(a,key=lambda x:x['t']))

def batch(job):
    seed,specs=job
    b=WaitStone(dict(P,seed=seed));b.interval_f=9
    if b.run(500,pause=160.2)!=b:
        return [(round(b.t,3),b.kills,0,'prefix')]*len(specs)
    rows=[]
    for spec in specs:
        c=b.fork(dict(chart(spec),seed=seed))
        r=c.run(500)
        rows.append((round(c.t,3),c.kills,len(c.units.keys() & c.load.keys()),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows

if __name__=='__main__':
    specs=[s for s in product([160.5,161.3,163.4,167],[174.166667,176,178,180],[182,185,188,190,192],[197,200,203],[189.2,191],[(),(6,1),(6,0)]) if s[0]<161.8 or not s[-1]]
    with ProcessPoolExecutor(9) as pool:
        rows=sum(pool.map(batch,[(136,specs[i:i+16]) for i in range(0,len(specs),16)]),[])
        result=sorted(zip(rows,specs),key=lambda x:(x[0][0],x[0][1]),reverse=True)
        print(len(rows),Counter(r[-1] for r in rows),result[0],flush=True)
        (HERE/'central_train.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
        top=[s for _,s in result[:12]]
        checks=list(pool.map(batch,[(s,top) for s in range(272,296)]))
        (HERE/'central_check.json').write_text(json.dumps([top,checks],ensure_ascii=False),'utf8')
        print(Counter(r[-1] for row in checks for r in row),max(r[0] for row in checks for r in row))
