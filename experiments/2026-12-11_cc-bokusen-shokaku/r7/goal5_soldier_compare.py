"""Separate spawn-to-walk lag from path geometry using observed bar samples."""
from goal5_air_targets import Probe,squad,DEST,json,dist
from statistics import mean

def compare(wait,rows):
    b=Probe(dict(squad.inputs(),seed=0))
    b.calls=[];b.aim=[];b.pairs=[];b.trag=[]
    b.mode='deployment'
    b.fish_cost=2
    b.margin=None
    b.soldier_wait_f=wait
    b.delay='keep'
    usable=[p for p in rows if p['A'] or p['B']]
    b.run(34,samples=[p['t'] for p in usable])
    assert not b.errors
    spawns=[x for x in b.log if x['event']=='spawn' and x['name']=='操戈' and x['pos']==(9,2)]
    assert len(spawns)==2
    diffs=[]
    for p,f in zip(usable,[f for f in b.frames if f['t']<=usable[-1]['t']+.001],strict=True):
        assert abs(p['t']-f['t'])<.001
        for key,enemy in zip('AB',spawns):
            if not p[key]:continue
            sim=f['enemies'].get(str(enemy['id']))
            error=dist(sim['pos'],p[key]['xy']) if sim else None
            diffs.append((p['j'],key,sim['pos'] if sim else None,error))
    groups={}
    for lo,hi in [(4194,4480),(4700,4786),(4796,4980),(4988,5070)]:
        for key in 'AB':
            d=[x[3] for x in diffs if lo<=x[0]<=hi and x[1]==key]
            if d:
                good=[x for x in d if x is not None]
                groups[key+str(lo)]=[len(good),len(d),round(mean(good),4) if good else None]
    return dict(wait=wait,spawns=spawns,errors=groups,positions=[x[:3] for x in diffs if x[0] in (4340,4480,4700,4786,4825,4980,5070)],
                jumps=[x[:4] for x in b.pairs],aim=[x[:2] for x in b.aim if 27<x[0]<30])

if __name__=='__main__':
    rows=json.loads((DEST/'soldier_route.json').read_text('utf8'))['rows']
    results=[compare(w,rows) for w in [0,*range(28,46)]]
    (DEST/'soldier_compare.json').write_text(json.dumps(results,ensure_ascii=False),'utf8')
    for r in results:
        if r['wait'] in (0,32,36,38,39,40,41,42,43):print(r['wait'],r['errors'],r['aim'])

