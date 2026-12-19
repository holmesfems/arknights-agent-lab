"""Compare pairs of cage activation and turn trap time on identical seed groups."""
from six_select import *
def batch(job):
    seed,cage=job
    p=chart(cage,(6,2),(6,0),145,149.5)
    b=setup(p,seed,461 if seed%2==0 else 445)
    assert b.run(500,pause=106.4)==b
    out=[]
    for q,t in {103.7:[((7,3),107.28),((6,2),108.5)],104.3:[((6,2),107.7),((6,2),108.1),((6,2),108.5)],104.6:[((6,2),107.28),((6,2),108.5)]}[cage]:
        a=chart(cage,q,(6,0),145,149.5,stone_t=t)
        c=b.fork(dict(b.plan,events=a))
        c.run(500,pause=260)
        out.append([[cage,q,t],seed,round(c.t,3),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'alive'])
    return out
if __name__=='__main__':
    jobs=product(range(2400,2432),[103.7,104.3,104.6])
    with ProcessPoolExecutor(5) as pool:
        data=sum(pool.map(batch,jobs),[])
    (HERE/'six_panel.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for s in sorted(set(str(x[0]) for x in data)):
        g=[x for x in data if str(x[0])==s]
        print(s,[sum(x[2]>t for x in g) for t in [160,180,215,250]],Counter(x[4] for x in g))
