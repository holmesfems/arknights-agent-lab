"""Stress test a 1F redeploy before delayed DP, unverified on the client."""
from dp_open import *
def edit(knife,second):
    p=plan(2430,2564,knife,second)
    return dict(p,events=[dict(e,t=2.6666667) if e['t']==3.1 else e for e in p['events']])
def test(knife):
    out=[]
    for m in ['launch','start']:
        b=start(edit(knife,3255),729,m)
        if b.run(500,pause=105)!=b:return []
        rows={}
        for second in range(3165,3271,6):
            c=b.fork(dict(edit(knife,second),seed=729,model=b.plan['model']))
            c.run(500,pause=161)
            rows[second]=round(c.t,3)
        out.append(rows)
    return [(knife,i,a,out[1][i]) for i,a in out[0].items()]
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        rows=sum(pool.map(test,range(2608,2661,4)),[])
    print(Counter(r[2] for r in rows),[r for r in rows if min(r[2:])>160][:6])
    (HERE/'dp_refund.json').write_text(json.dumps(rows),'utf8')
