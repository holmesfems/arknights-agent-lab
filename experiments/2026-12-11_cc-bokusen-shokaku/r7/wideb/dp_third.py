"""Find an affordable third activation without disturbing the 118s stones."""
from dp_delay import *
def third(i,s):
    p=edit(2614,s)
    return dict(p,events=[dict(e,t=round(i/30,7)) if e['t']==81 else e for e in p['events']])
def phases(i):
    b=start(third(i,3255),729,'launch')
    if b.run(500,pause=105)!=b:return []
    rows=[]
    for s in range(3165,3290,9):
        c=b.fork(dict(third(i,s),seed=729,model=b.plan['model']))
        c.run(500,pause=161)
        rows.append((i,s,round(c.t,3)))
        if c.t>160:break
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        rows=sum(pool.map(phases,range(2380,2461,2)),[])
    print(Counter(r[2] for r in rows),[r for r in rows if r[2]>160][:8])
    (HERE/'dp_third.json').write_text(json.dumps(rows),'utf8')
