"""Vary the three middle stones after the 1F opening, same plan under both assumptions."""
from dp_refund import *
def delay(second,dt):
    p=edit(2614,second)
    return dict(p,events=[dict(e,t=round(round(e['t']*30+dt)/30,7)) if 118<=e['t']<130 else e for e in p['events']])
def scan(second):
    rows=[]
    for m in ['launch','start']:
        b=start(delay(second,0),729,m)
        assert b.run(500,pause=118)==b
        row=[]
        for dt in range(0,81,4):
            c=b.fork(dict(delay(second,dt),seed=729,model=b.plan['model']))
            c.run(500,pause=181)
            row.append(round(c.t,3))
        rows.append(row)
    return [(second,i*4,a,b) for i,(a,b) in enumerate(zip(*rows))]
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        rows=sum(pool.map(scan,range(3165,3240,7)),[])
    print(Counter(r[2] for r in rows),[r for r in rows if min(r[2:])>180][:8])
    (HERE/'dp_delay.json').write_text(json.dumps(rows),'utf8')
