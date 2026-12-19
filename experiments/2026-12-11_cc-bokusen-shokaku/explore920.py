from resume920 import *
from concurrent.futures import ProcessPoolExecutor
def plan(x):
    n,st,dt,ct,mt,kt,sw,td,alt=x
    p=candidate(n,st,ct,mt,33.4,kt,sw,delay=dt)
    e=p['events']
    e[11]['facing']=td
    if alt:
        e.append(ret(51.8,ASH))
        n2=E if n==ASC else ASC
        e.extend([dep(alt[0],n2,*alt[1]),skill(alt[0]+(21.3 if n2==E else 5.2),n2,2)])
    return p
def outcome(b):
    return dict(t=b.t,k=b.kills,leaks=b.leaks,deaths=b.deaths,errors=b.errors,
        air=sum(max(0,e['hp'])for i,e in b.enemies.items() if i<=2),
        binds=sum(l['event']=='ethan_bind' for l in b.log),dp=b.dp)
def once(args):
    x,seed=args
    return outcome(run13(plan(x),seed))
def sweep(items,seeds,file):
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(once,itertools.product(items,seeds),chunksize=3))
    data=[dict(key=x,scores=rows[i*len(seeds):(i+1)*len(seeds)]) for i,x in enumerate(items)]
    Path(file+'.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    valid=[r for r in data if not any(q['errors'] for q in r['scores'])]
    print(len(data),len(valid),flush=True)
    for r in sorted(valid,key=lambda r:sum(q['t']+q['k']*4 for q in r['scores']),reverse=True)[:5]:
        print(r['key'],[(s['t'],s['k'],s['binds']) for s in r['scores'][:4]])
    return valid
if __name__=='__main__':
    tiles=[(3,1,'right'),(3,1,'down'),(3,2,'up'),(4,2,'left'),(3,2,'right'),(4,3,'up')]
    rng=random.Random(920)
    a=list(itertools.product([E,ASC],tiles,[0],[(9,3),(9,4)],[29.9],[37],[40,42],['left'],[None]))
    for i in range(300):
        a.append((rng.choice([E,ASC]),rng.choice(tiles[:4]),rng.choice([0,.5,2,4]),rng.choice([(9,3),(9,4),(9,5)]),
        rng.choice([29.8,30.8,32,33]),rng.choice([33.8,36,40,42]),rng.choice([40,41,42,43]),rng.choice(['left','left','down','right']),None))
    good=sweep(a,[0],'screen920a')
    b=[]
    for n in (E,ASC):
        top=sorted([d for d in good if d['key'][0]==n],key=lambda d:d['scores'][0]['t'],reverse=True)
        for item in top[:7]:
            for tile in tiles+[(3,0,'down'),(4,2,'up')]:
                if tile[:2]==item['key'][1][:2]:continue
                b.append(item['key'][:-1]+((61,tile),))
    sweep(b,[0,1,2],'screen920b')
