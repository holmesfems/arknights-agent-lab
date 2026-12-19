"""Screen earlier cages and the first Mantra activation on the CD-corrected plan."""
from wait_stone import WaitStone, HERE, json, ProcessPoolExecutor
from itertools import product
from collections import Counter
from random import Random

P=json.loads((HERE/'cycle.json').read_text('utf8'))


def chart(params):
    t1,t2,m1,mag,lag,m2,drone=params
    ts={14:t1,28:t2,27:m1,41:mag,50:round(t2+70+lag,3),53:m2}
    events=[dict(a,t=ts.get(i,a['t'])) for i,a in enumerate(P['events'])]
    events[40]['pos']=list(drone)
    return dict(P,events=sorted(events,key=lambda a:a['t']))


def batch(task):
    seed,group=task
    base=WaitStone(dict(P,seed=seed))
    base.interval_f=9
    base.run(500,pause=28.89)
    out=[]
    for spec in group:
        b=base.fork(dict(chart(spec),seed=seed))
        r=b.run(500)
        op=len(b.units.keys() & b.load.keys())
        hp=sum(e['hp'] for i,e in b.enemies.items() if i<=38)/1000
        out.append([round(b.t,3),b.kills,op,round(hp,2),b.errors[0]['reason'] if b.errors else
                    b.leaks[0]['id'] if b.leaks else r['outcome']])
    return out


def rank(pool,specs,seeds):
    jobs=[(s,specs[i:i+12]) for s in seeds for i in range(0,len(specs),12)]
    data={s:[] for s in seeds}
    for (s,_),r in zip(jobs,pool.map(batch,jobs)):
        data[s].extend(r)
    def score(rows):
        return (sum(t>=220 for t,*_ in rows),sum(t>=200 for t,*_ in rows),
                round(sum(t+2*k+5*n-hp*.06 for t,k,n,hp,_ in rows),3))
    result=sorted([(score(rows),spec,rows) for spec,rows in zip(specs,zip(*data.values()))],reverse=True)
    print(result[0][:2],result[0][2][:3],Counter(r[4] for x in result for r in x[2]).most_common(6),flush=True)
    return result


if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        grid=list(product([29.1,30.5,31.8,33.03,34.83],[.12,1.8,3.5],
                          [94.5,97,100,102,105],[141.5,145,148],[.17,3],[181,188],[(3,1)]))
        specs=[(a,round(a+70+d,2),*rest) for a,d,*rest in grid if a+d<37]
        top=rank(pool,specs,[136])
        (HERE/'early_train.json').write_text(json.dumps(top),'utf8')
        selected=[s for score,s,_ in top[:24]]
        test=rank(pool,selected,range(200,208))
        (HERE/'early_test.json').write_text(json.dumps(test),'utf8')
