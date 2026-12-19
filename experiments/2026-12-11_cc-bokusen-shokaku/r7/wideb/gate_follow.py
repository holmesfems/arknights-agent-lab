from return84 import *

def batch(seed):
    a=plan()
    b=replay(a,seed,True)
    out=[]
    for t in (163.2,165,166.8,168.6,169.8):
        q=[dict(e,t=t) if i==47 else e for i,e in enumerate(a)]
        c=b.fork(dict(b.plan,events=q))
        c.run(500,pause=250)
        out.append([seed,t,c.t,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'ok'])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        data=sum(pool.map(batch,range(3100,3132)),[])
    (HERE/'gate_follow.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for t in sorted(set(x[1] for x in data)):
        g=[x for x in data if x[1]==t]
        print(t,[sum(x[2]>k for x in g) for k in (175,200,220,249)],Counter(x[3] for x in g))
