"""Delay the two coin carriers on the right before they approach the formation."""
from early import P, WaitStone, HERE, json, ProcessPoolExecutor, product, Counter

TILES=[(7,0),(8,0),(9,3),(9,5),(8,3),(3,0)]
def chart(spec):
    start,m,seq=spec
    a=[dict(e,t=m) if e['t']==197 else e for e in P['events'] if e['t']<182 or e.get('value')!='Stone']
    for j,k in enumerate(seq):
        a.append(dict(t=round(start+4.1*j,3),op='device',value='Stone',pos=list(TILES[k]),cost=2))
    return dict(P,events=sorted(a,key=lambda x:x['t']))

def batch(job):
    seed,specs=job
    base=WaitStone(dict(P,seed=seed));base.interval_f=9
    base.run(500,pause=181)
    out=[]
    for spec in specs:
        b=base.fork(dict(chart(spec),seed=seed))
        r=b.run(500)
        alive=len(b.units.keys() & b.load.keys())
        hp=round(sum(e['hp'] for i,e in b.enemies.items() if i<=38)/1000,1)
        out.append((round(b.t,3),b.kills,alive,hp,b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else r['outcome']))
    return out

def scan(specs,seeds,pool):
    jobs=[(s,specs[i:i+20]) for s in seeds for i in range(0,len(specs),20)]
    data={s:[] for s in seeds}
    for (s,_),r in zip(jobs,pool.map(batch,jobs)):
        data[s].extend(r)
    def score(rows):
        return (sum(t>=220 for t,*_ in rows),sum(t>=213 for t,*_ in rows),
                round(sum(t+2*k+4*n-hp*.1 for t,k,n,hp,_ in rows),3))
    result=sorted([(score(rows),spec,rows) for spec,rows in zip(specs,zip(*data.values()))],reverse=True)
    print(result[0][:2],result[0][2][:3],Counter(r[4] for x in result for r in x[2]).most_common(6),flush=True)
    return result

if __name__=='__main__':
    with ProcessPoolExecutor(9) as pool:
        specs=[(t,m,(x,y,z,w,3,2,3)) for t,m,x,y,z,w in product([182,186,190,192,194,196],[194,197,200],[0,1,2],[0,1,2,3],[0,1,2,3],[0,1,2,3])]
        rows=scan(specs,[136],pool)
        (HERE/'coin_train.json').write_text(json.dumps(rows),'utf8')
        top=scan([s for _,s,_ in rows[:16]],range(200,208),pool)
        (HERE/'coin_test.json').write_text(json.dumps(top),'utf8')
