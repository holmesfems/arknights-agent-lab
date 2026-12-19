"""Test the feasibility of paying for Fortune, mountain drone and six stones."""
from early import P, WaitStone, HERE, json, ProcessPoolExecutor, product, Counter
from fortune import chart as opening

def chart(spec):
    t,mag,ines,knife,ret=spec
    p=opening([149,153.6,.85,159,141.5,[3,1],160.5,174.1666667])
    times={48:t,54:mag,82:ines,106.8:knife,108.1:round(knife+1.15,2),116:ret}
    a=[dict(e,t=times.get(e['t'],e['t'])) for e in p['events'] if not 113.7<=e['t']<135 or e['t']==116]
    a.append(dict(op='device',t=109.95,pos=[6,0],value='Drone',cost=3))
    a.extend(dict(op='device',t=round(118.15+4.03*j,2),pos=[9,5 if j<3 else 3],value='Stone',cost=2) for j in range(6))
    return dict(p,events=sorted(a,key=lambda e:e['t']))

def batch(spec):
    t,mag,ines=spec
    base=WaitStone(dict(chart((*spec,108,110.2)),seed=136))
    if base.run(500,pause=98)!=base:return []
    rows=[]
    for k,r in product([98.5,100,102,104,106,107.5,108.5],[109.65,110.25,114]):
        s=(*spec,k,r)
        c=base.fork(dict(chart(s),seed=136));c.run(500,pause=141)
        rows.append((c.t,c.kills,c.dp,c.rec.phase,s))
    return rows

if __name__=='__main__':
    specs=list(product([46.6,47,48,49,50],[52.5,53,53.5,54,55,56],[80,81,81.5,82,82.5,83]))
    with ProcessPoolExecutor(9) as pool:
        rows=sum(pool.map(batch,specs),[])
    rows.sort(reverse=True)
    print(len(rows),Counter(r[0] for r in rows),rows[:3])
    (HERE/'budget.json').write_text(json.dumps(rows),'utf8')
