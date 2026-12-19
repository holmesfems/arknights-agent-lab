"""Screen Mantra and Ines timing against the high-variance fourth cage."""
from adaptive import choose, WaitStone, ProcessPoolExecutor, HERE, json, Counter
from itertools import product
P=choose({'fish':'110'})[1]
SEEDS=[800,806,815,838,839,846,852,853,854,857,863,864,870,873,874,879,880,887,890,891]
def chart(man=267,ines=281.75,skill=283.35,mag=249,drone=(3,1),stone=312):
    times={267:man,281.75:ines,283.35:skill,249:mag,308.3:stone}
    a=[dict(e,pos=list(drone)) if e['t']==255 else dict(e,t=times.get(e['t'],e['t'])) for e in P['events']]
    return dict(P,events=sorted(a,key=lambda e:e['t']))
def start(s,cut):
    b=WaitStone(dict(P,seed=s));b.interval_f=9
    assert b.run(500,pause=cut)==b
    return b
def result(c,until=500):
    r=c.run(500,pause=until)
    return (round(c.t,3),c.kills,c.errors[0]['reason'] if c.errors else c.leaks[0]['id'] if c.leaks else 'clear' if c.kills==57 else 'ok')
def batch(s):
    b=start(s,265)
    rows=[]
    for man in [265.15,265.5,266,266.5,267,267.5,268,268.5,269,270,271,272,273,274,275,276]:
        a=b.fork(dict(chart(man),seed=s))
        if a.run(500,pause=281.46)!=a:
            rows.extend([(round(a.t,3),a.kills,'prefix')]*4)
            continue
        for i,k in INES:
            c=a.fork(dict(chart(man,i,k),seed=s))
            rows.append(result(c,321))
    return rows
INES=[(281.75,283.35),(281.5,282.6),(282.1,283.2),(282.6,283.8)]
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,SEEDS))
    (HERE/'horizontal.json').write_text(json.dumps(rows),'utf8')
    for gate in (290,294,300,316):
        a=[sum(t>=gate for t,*_ in rs) for rs in zip(*rows)]
        print(gate,sorted(enumerate(a),key=lambda x:-x[1])[:6],sum(any(t>=gate for t,*_ in rs) for rs in rows))
