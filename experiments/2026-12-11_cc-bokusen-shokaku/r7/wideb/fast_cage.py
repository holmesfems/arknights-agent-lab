"""Advance Tragoedia one bird interval. Fortune must wait until the cage expires."""
from single_gate import *
def plan86(t=29.1,second=99.3,third=169.6,cash=109.1):
    a=chart(104,(6,2),(5,0),142,150.65,stone_t=108.5)
    ts={14:t,27:second,30:cash,42:152.5,45:157.4,46:160.5,48:third,50:181,74:265.2}
    return sorted([dict(e,t=ts.get(i,e['t'])) for i,e in enumerate(a) if i!=47],key=lambda e:e['t'])
def test86(seed):
    out=[]
    for t in [29.05,29.15,29.25,29.35]:
        a=plan86(t,t+.25+70,t+.55+140)
        try:b=setup(a,seed)
        except ValueError as exc:
            out.append([seed,t,0,str(exc)]);continue
        if b.run(500,pause=139)==b:
            b=branch(b,21,False)
            if b.run(500,pause=147)==b:
                try:c=trial(b,*TIMES[79],3.97,.6,0,.18,1.13,resume=True)
                except AssertionError:
                    b.run(500,pause=155.65)
                else:
                    if c is not None:
                        b=c
                        b.shape='tile'
                        if b.run(500,pause=176)==b:
                            b.shape='base'
                            b.run(500,pause=250)
        out.append([seed,t,round(b.t,3),b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else 'ok'])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(test86,range(3100,3124)),[])
    (HERE/'fast_cage.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for t in sorted(set(x[1] for x in data)):
        rows=[x for x in data if x[1]==t]
        print(t,[sum(x[2]>=k for x in rows) for k in [140,160,169,175,200,220]],Counter(str(x[3]) for x in rows).most_common(5))
