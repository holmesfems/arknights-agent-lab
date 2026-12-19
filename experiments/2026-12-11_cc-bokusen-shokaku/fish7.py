from odds7 import *
def vary(x):
    t,xy,dt,ma=x
    p=plan()
    p[26]['t']=t
    p[28]['t']=ma
    p[33]=stone(dt,*xy)
    return sorted(p,key=lambda a:a['t'])
def test(x):
    b=sim(vary(x),rolls=(9,8,9,8))
    return dict(x=x,k=b.kills,t=b.t,errors=b.errors,leak=b.leaks)
if __name__=='__main__':
    keys=list(itertools.product([32.8,34.4,36.2,38.2,40.2],[(4,3),(4,2),(3,0),(4,1),(5,0),(4,4)], [51.7,53.2],[36,38.3,39]))
    with ProcessPoolExecutor(max_workers=6) as pool:
        data=list(pool.map(test,keys,chunksize=3))
    valid=sorted([r for r in data if not r['errors']],key=lambda r:(r['t'],r['k']),reverse=True)
    print(len(valid),valid[:2])
    Path('fish7.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
