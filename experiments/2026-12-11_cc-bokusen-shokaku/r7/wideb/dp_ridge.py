"""Track which stone leaves (9,0) armed at the next wave."""
from dp_visible import *
def shift(p,early,late,mag):
    def offset(e):
        t=e['t']
        if t==202.5:return mag
        if e.get('value')!='Stone':return 0
        if 192<=t<208:return early
        if 208<t<221:return late
        return 0
    return dict(p,events=sorted([dict(e,t=round((round(e['t']*30)+offset(e))/30,7)) for e in p['events']],key=lambda e:e['t']))
def base(seed):
    b=WaitStone(start(delay(3180,60),seed,'launch').plan);b.interval_f=9
    assert b.run(500,pause=190)==b
    return b
def scan(early):
    b=base(729)
    rows=[]
    for mag in (-30,-15,0,15,30,45):
        c=b.fork(shift(b.plan,early,early,mag))
        if c.run(500,pause=206)!=c:continue
        for late in range(early,46,5):
            d=c.fork(shift(b.plan,early,late,mag))
            if d.run(500,pause=214)!=d:continue
            armed=(9,0) in d.stones
            if armed:d.run(500)
            rows.append((early,late,mag,armed,d.t,d.kills,d.errors[0]['reason'] if d.errors else d.leaks[0]['id'] if d.leaks else None))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        rows=sum(pool.map(scan,range(-48,31,6)),[])
    (HERE/'dp_ridge.json').write_text(json.dumps(rows),'utf8')
    print(len(rows),Counter(x[-1] for x in rows if x[3]),sorted(rows,key=lambda r:-r[4])[:5])
