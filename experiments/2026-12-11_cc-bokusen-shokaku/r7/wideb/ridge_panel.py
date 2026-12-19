"""Conditional comparisons after the first ridge hit, paired by RNG seed."""
from ridge_turn import branch, setup, chart, HERE, json
from six import ProcessPoolExecutor, Counter, product

def batch(job):
    seed,cage=job
    a=chart(cage,(6,2),(5,0),145,154.05)
    b=setup(a,seed,461 if seed%2==0 else 445)
    assert b.run(500,pause=106.4)==b
    out=[]
    for drone,t in [(5,107.28),(5,108.5),(6,107.28)]:
        actions=chart(cage,(6,2),(drone,0),145,154.05,stone_t=t)
        c=b.fork(dict(b.plan,events=actions))
        if c.run(500,pause=139)==c:
            c=branch(c,21,False)
        else:
            raise ValueError((c.t,c.errors,c.leaks))
        c.run(500,pause=146)
        e=c.enemies.get(26)
        turn=bool(e and e['pos'][0]>6 and e['pos'][1]<1)
        if not c.errors and not c.leaks:
            c.run(500,pause=260)
        shots=[r['target'] for r in c.log if r['event']=='coin' and r['id']==31]
        out.append([[cage,drone,t],seed,round(c.t,3),turn,shots,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'alive'])
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(batch,product(range(2400,2432),[104,104.3,104.6])),[])
    (HERE/'ridge_panel.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for s in sorted(set(str(x[0]) for x in data)):
        g=[x for x in data if str(x[0])==s]
        print(s,sum(x[3] for x in g),sum('バグパイプ' in x[4] for x in g),[sum(x[2]>t for x in g) for t in [160,180,215,250]],Counter(x[5] for x in g))
