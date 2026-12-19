from explore920 import *
def shift(x):
    kt,sw,t,m,a,d,ct,mt,mode=x
    p=candidate(ASC,(4,2,'left'),(9,ct),mt,33.4,kt,sw,0)
    e=[z for z in p['events'] if z['t']<t and z.get('name')!=ASC or (z['op']=='deploy' and z.get('name')==ASC)]
    kx,ky,kd=mode
    e.extend([dict(dev(t,'Anchor',kx,ky),facing=kd),dep(t+.25,MANTRA,*m),dep(t+.5,ASC,*a),
              skill(t+5.5+d,MANTRA),skill(t+5.8+d,ASC,2)])
    p['events']=sorted(e,key=lambda z:z['t'])
    return p
def measure(pair):
    x,i=pair
    return outcome(run13(shift(x),i))
def batch(items,seeds,file):
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(measure,itertools.product(items,seeds),chunksize=3))
    data=[dict(key=x,scores=rows[i*len(seeds):(i+1)*len(seeds)]) for i,x in enumerate(items)]
    Path(file+'.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    valid=[r for r in data if not any(q['errors'] for q in r['scores'])]
    print(len(data),len(valid),flush=True)
    for r in sorted(valid,key=lambda r:sum(q['t']+q['k']*5 for q in r['scores']),reverse=True)[:4]:
        print(r['key'],[(s['t'],s['k'],round(s['air'])) for s in r['scores'][:4]])
    return valid
if __name__=='__main__':
    rng=random.Random(354)
    items=[]
    for a in [(3,1,'down'),(3,2,'up'),(4,2,'left'),(3,2,'left'),(3,3,'up')]:
        for m in [(2,4,'left'),(2,3,'left'),(2,3,'down'),(2,4,'up'),(2,2,'down'),(2,2,'left')]:
            for mode in [(2,2,'down'),(2,3,'up'),(2,4,'up'),(2,3,'right')]:
                area=battle.cells(EXTRA[KAL]['grid'],mode[:2],mode[2])
                if a[:2] not in area or m[:2] not in area or m[:2]==mode[:2]:continue
                for i in range(12):
                    items.append((rng.choice([35,39,40.5]),rng.choice([40,41,42]),rng.choice([47,49,51,53,55,57]),m,a,rng.choice([0,1,3,5]),rng.choice([3,4,5]),rng.choice([30,32,33]),mode))
    print(len(items),flush=True)
    batch(items,[0],'search_anchors')
