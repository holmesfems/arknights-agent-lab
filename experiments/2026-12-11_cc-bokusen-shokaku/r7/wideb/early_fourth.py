"""Catch the 248.06s leak with an earlier third and fourth cage activation."""
from portal_phase import *
def catch(tr,d=1.25,mag=201.5,shift=.5):
    p=portal(d,(9,5),mag,shift)
    times={178:tr,248.06:round(tr+70.06,3)}
    return dict(p,events=sorted([dict(e,t=times.get(e['t'],e['t'])) for e in p['events']],key=lambda e:e['t']))
def batch(s):
    b=start(s,176)
    rows=[]
    for tr in (176.5,177,177.25,177.5,177.6,177.7,177.8,177.9,177.95):
        a=b.fork(dict(catch(tr),seed=s))
        if a.run(500,pause=190)!=a:continue
        for d,mag in product([1.25,1.5],[201.4,201.5,201.6]):
            c=a.fork(dict(catch(tr,d,mag),seed=s))
            if c.run(500,pause=224)!=c:continue
            for shift in (.3,.4,.5):
                spec=tr,d,mag,shift
                rows.append((spec,result(c.fork(dict(catch(*spec),seed=s)))))
    return rows
if __name__=='__main__':
    seeds=[463,474,478,468,469,479]
    with ProcessPoolExecutor(6) as pool:
        rows=list(pool.map(batch,seeds))
    (HERE/'early_fourth.json').write_text(json.dumps(rows),'utf8')
    for s,rs in zip(seeds,rows):print(s,max(rs,key=lambda x:x[1][0],default=None),Counter(x[1][-1] for x in rs))
