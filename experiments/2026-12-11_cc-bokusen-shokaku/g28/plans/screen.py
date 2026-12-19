"""Tune timings on development seed 0 and check the worst tick rate."""
from study import *
from plan import build
from itertools import product
def test(job):
    key,p,h=job
    x=engine.simulate(p,210,hz=h,samples=[119.5,125,140,155])
    out=dict(option=key,hz=h,valid=x['valid'],errors=x['errors'][:1],defense=(x['metrics'] or {}).get('defense'),kills=(x['metrics'] or {}).get('kills'))
    for f in x['frames']:
        if f['t'] in [119.5,125,140,155]:
            out[str(f['t'])]=dict(dp=f['dp'],kills=f['kills'],hp={n:u['hp'] for n,u in f['units'].items() if '檻' in n or n in ['トラゴーディア','マゼラン','ウァン']})
    return out
def init(m):
    global engine
    import study
    study.setup(m)
    engine=study.engine
def opts():
    for swap,man,trag,mag in product([True,False],[95.8,97,99,101.5,104,106],[105.3,110,113,116.2,118.6],[119,121.7,124.75]):
        if abs(man-trag)<.35:continue
        yield (swap,man,trag,mag),build(swap,man=man,trag=trag,mag=mag)
def run(m,options,n):
    plans=dict(options)
    with ProcessPoolExecutor(6,initializer=init,initargs=(m,)) as pool:
        trials=list(pool.map(test,((k,p,10)for k,p in plans.items()),chunksize=3))
        order=sorted([r for r in trials if r['valid']],key=lambda r:r['defense'],reverse=True)
        groups=[order] if n!='screen' else [[r for r in order if r['option'][0]==v]for v in [True,False]]
        for g in groups:
            print(m,len(g),[(r['option'],r['defense'])for r in g[:8]],flush=True)
        selected=[r['option'] for g in groups for r in g[:14]]
        multi=list(pool.map(test,((k,plans[k],h) for k in selected for h in (5,20,30)),chunksize=3))
    save(m+'_'+n+'.json',trials+multi)
    def rank(k):
        return min((r['defense'] or 0) if r['valid'] else 0 for r in trials+multi if r['option']==k)
    for g in groups:
        print([(r['option'],rank(r['option']))for r in sorted(g[:14],key=lambda r:-rank(r['option']))[:6]])
if __name__=='__main__':
    run(sys.argv[1],opts(),'screen')
