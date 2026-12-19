"""Look for a legal substitute when the blocker is already standing on (3,0)."""
from frame_panel import *
from itertools import product
def batch(seed):
    b=Model(dict(P,seed=seed))
    assert b.run(500,pause=229.6)==b
    rows=[]
    for q,z in product([(3,1),(3,2),(3,3),(5,0),(4,0),(1,0),()],[(3,1),(3,0),(3,2),(5,0),()]):
        a=[dict(e,pos=list(q)) if e['t']==229.6 else dict(e,pos=list(z)) if e['t']==237.8 else e for e in P['events'] if (q or e['t']!=229.6) and (z or e['t']!=237.8)]
        c=b.fork(dict(b.plan,events=a))
        r=c.run(500)
        rows.append((q,z,round(c.t,3),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else r['outcome']))
    return rows
if __name__=='__main__':
    seeds=[r['seed'] for r in json.loads((HERE/'frame_panel.json').read_text()) if r['end']==229.6]
    with ProcessPoolExecutor(10) as pool:
        data=list(pool.map(batch,seeds))
    (HERE/'occupied_lane.json').write_text(json.dumps(dict(zip(seeds,data))),'utf8')
    for rows in zip(*data):
        if sum(isinstance(r[-1],int) for r in rows)==len(rows):print(rows[0][:2],max(x[2] for x in rows),Counter(x[-1] for x in rows))
    print(max((x for row in data for x in row),key=lambda x:x[2]))
