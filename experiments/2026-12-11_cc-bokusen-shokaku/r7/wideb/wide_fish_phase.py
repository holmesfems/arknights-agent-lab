"""Test whether early skill timings shift the 181s glyph pattern."""
from horizontal import *
from observe import observe
def early(m,t):
    times={94.5:m,104:t}
    return dict(P,events=sorted([dict(e,t=times.get(e['t'],e['t'])) for e in P['events']],key=lambda x:x['t']))
GRID=list(product([94.5,95,96,97,98,99,100,101,102,103,104,104.8],[104,107.9]))
def batch(s,grid=GRID):
    b=start(s,94.4)
    rs=[]
    for m,t in grid:
        c=b.fork(dict(early(m,t),seed=s))
        if c.run(500,pause=181)!=c:
            rs.append([m,t,None,c.t,c.errors[0]['reason'] if c.errors else c.leaks[0]['id']])
            continue
        fish=observe(c)['fish']
        if fish=='110':c.run(500,pause=265)
        rs.append([m,t,fish,round(c.t,2),c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else None])
    return rs
if __name__=='__main__':
    seeds=[459,463,465,468,474,456,458,460,464,467]
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,seeds))
    (HERE/'fish_phase.json').write_text(json.dumps(rows),'utf8')
    for spec,rs in zip(GRID,zip(*rows)):
        print(spec,Counter(x[2] for x in rs),sum(x[3]>260 for x in rs))
