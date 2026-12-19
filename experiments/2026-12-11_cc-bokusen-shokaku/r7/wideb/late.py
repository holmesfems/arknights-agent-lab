"""Search the second Magallan cycle after the middle fish. Use an independent check panel."""
from wideb_audit import HERE, Model, ProcessPoolExecutor, json
from itertools import product
from collections import Counter
from sweep_middle import chart, archived

BASE = chart((1,145,(3,1),2,184,162.7,0))


def change(spec):
    drone, mag, ines, stone, mantra = spec
    events=[]
    for a in BASE['events']:
        if a['t']==179.6:
            a=dict(a,pos=list(drone))
        if a['t']==204.0666667:
            a=dict(a,t=mag)
        if a['t']==189.1666667:
            a=dict(a,t=ines)
        if a['t']==193.9666667:
            a=dict(a,t=stone,pos=[7,0])
        if a['t']==184:
            a=dict(a,t=mantra)
        events.append(a)
    return dict(BASE,events=sorted(events,key=lambda a:a['t']))


def evaluate(args):
    seed,specs,end=args
    base=Model(archived(BASE,seed))
    if base.run(end,pause=179.5) is not base:
        return [[base.t,base.kills,'prefix',0,0]]*len(specs)
    out=[]
    for s in specs:
        p=change(s)
        b=base.fork(archived(dict(p,events=[a for a in p['events'] if a['t']<=end]),seed))
        r=b.run(end)
        out.append([round(b.t,3),b.kills,r['outcome'],
                    len([n for n in b.units if n in b.load]),
                    b.leaks[0]['id'] if b.leaks else b.errors[0]['reason'] if b.errors else None])
    return out


def screen(pool,specs,seeds,end):
    rows=list(pool.map(evaluate,[(seed,specs,end) for seed in seeds]))
    def key(results):
        return (sum(o in ('TIMEOUT','VICTORY') for _,_,o,*_ in results),
                sum(t+2*k+4*n for t,k,o,n,_ in results))
    return sorted([(key(group),s,group) for s,group in zip(specs,zip(*rows))],reverse=True)


if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        specs=list(product([(6,1),(7,1),(8,0),(7,0)],[190.2,194,198,202],[189.2,192,195],[182,187,193.9],[184]))
        train=screen(pool,specs,[4,6,13,15,16,17,19,21],216)
        print(train[0],flush=True)
        specs=[(*s[:-1],mt) for _,s,_ in train[:6] for mt in [180,184,188,192]]
        test=screen(pool,specs,range(24,40),230)
        print(test[0],flush=True)
        best=change(test[0][1])
        (HERE/'late.json').write_text(json.dumps(best,ensure_ascii=False,indent=2),'utf8')
        check=screen(pool,[test[0][1]],range(40,104),500)
        print(check[0][0],Counter(x[2] for x in check[0][2]),max(x[0] for x in check[0][2]))
        (HERE/'late_results.json').write_text(json.dumps(dict(train=train,test=test,check=check),ensure_ascii=False),'utf8')
