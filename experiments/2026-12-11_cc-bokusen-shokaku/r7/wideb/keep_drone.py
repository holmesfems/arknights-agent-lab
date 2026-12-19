"""Drop the support drone after Magallan recalls the bait, before the DP payout."""
from horizontal import *
def plan(q,man):
    p=chart(man,282.1,283.2)
    a=[dict(e,pos=list(q),t=264.5) if e['t']==255 else e for e in p['events'] if e['t']!=255 or q]
    return dict(p,events=sorted(a,key=lambda e:e['t']))
SPECS=list(product([(3,1),(3,2),(4,2),(),(6,0)], [265.5,267,270,274,275.5,276,276.5,277,277.5,278]))
def batch(s):
    b=start(s,254.9)
    return [result(b.fork(dict(plan(*spec),seed=s))) for spec in SPECS]
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,SEEDS))
    (HERE/'keep_drone.json').write_text(json.dumps(rows),'utf8')
    for gate in (290,294,300,316,350):
        a=[sum(t>=gate for t,*_ in rs) for rs in zip(*rows)]
        print(gate,sorted(zip(SPECS,a),key=lambda x:-x[1])[:4],sum(any(t>=gate for t,*_ in rs) for rs in rows))
    print(Counter(x[-1] for rs in rows for x in rs))
