"""Probe the actual launch interval, retaining the five early throws and 139.8 sixth."""
from six import *
def batch(job):
    seed,cage=job
    a=chart(cage,(6,2),(6,0),145,149.3)
    b=setup(a,seed)
    if b.run(500,pause=106.4)!=b:return []
    out=[]
    for stone,t in product([(6,2),(7,3),(7,2)],(106.5,106.9,107.3,107.7,108.1,108.5,109)):
        p=chart(cage,stone,(6,0),145,149.3,stone_t=t)
        c=b.fork(dict(b.plan,events=p))
        c.run(500,pause=181)
        held=[r['t'] for r in c.log if r['event']=='capture' and r['pos']==(6,3) and 19 in r['ids']]
        out.append([[cage,stone,t],seed,round(c.t,3),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok',held[:1]])
    return out
if __name__=='__main__':
    jobs=list(product([2300,2301,2303,2305,2306,2310],(103.45,103.7,104,104.3,104.6)))
    with ProcessPoolExecutor(6) as pool:
        data=sum(pool.map(batch,jobs),[])
    print(len(data),Counter(x[4] for x in data),Counter(str(x[0]) for x in data if x[2]>180).most_common(8))
    (HERE/'six_open.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
