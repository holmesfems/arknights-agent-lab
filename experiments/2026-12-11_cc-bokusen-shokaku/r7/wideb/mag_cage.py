"""Search the fourth drone bind phase on the horizontal branch."""
from horizontal import *
SPECS=list(product([248.1,248.3,248.5,248.7,249,249.25,249.5,249.75,250,250.25,250.5,250.75,250.9],[265.5,266.5,267,275.5,276]))
def batch(s):
    b=start(s,248.08)
    return [result(b.fork(dict(chart(m,282.1,283.2,mag),seed=s))) for mag,m in SPECS]
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,SEEDS))
    (HERE/'mag_cage.json').write_text(json.dumps(rows),'utf8')
    for gate in (290,294,300,316,350):
        a=[sum(t>=gate for t,*_ in rs) for rs in zip(*rows)]
        print(gate,sorted(zip(SPECS,a),key=lambda x:-x[1])[:4],sum(any(t>=gate for t,*_ in rs) for rs in rows))
    print(Counter(x[-1] for rs in rows for x in rs))
