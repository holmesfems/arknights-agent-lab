"""Reproduce the upstream divergence and save the model evidence."""
from utility import SEEDS, S, Trial, squad, thirteen, r6, OUT, ProcessPoolExecutor
from battle import DATA

def trace(k,seed=0):
    p=squad.inputs() if k==50 else thirteen(k)[0]
    b=Trial(dict(p,seed=seed))
    b.mode='deployment'
    b.fish_cost=2
    b.run(330,pause=111)
    counted=[x for x in b.log if x['event']=='kill' and x['id']<len(DATA['spawns'])]
    events=[]
    for x in b.log:
        if x['event'] in ('burst','absorb','nerve','kill') and x.get('id') in (6,12,63,64):
            events.append(x)
        elif x['event']=='hit' and (x.get('target') in (6,12) and x['kind']=='element'
            or x['source']=='トラゴーディア' and 60<=x['t']<65):
            events.append(x)
    return dict(counted=counted[:13],events=events,leak=b.leaks[:1])

def compare(task):
    k,seed=task
    obs=r6.read(OUT/'utility_film.json')[str(k)]
    kills=trace(k,seed)['counted']
    return dict(trial=k,seed=seed,points=[dict(n=o['kills'],actual=o['t'],predicted=x['t'],
        id=x['id'],delta=round(x['t']-o['t'],3)) for o in obs for x in kills[o['kills']-1:o['kills']]])

if __name__=='__main__':
    keys=(*S,50)
    with ProcessPoolExecutor(max_workers=3) as pool:
        data=dict(zip(keys,pool.map(trace,keys)))
        panel=list(pool.map(compare,[(k,s) for k in S for s in (50002,*SEEDS)]))
    r6.save(OUT/'utility_edges.json',panel,True)
    for k,row in data.items():
        print(k,[(x['id'],x['t']) for x in row['counted'][8:]],row['leak'])
    r6.save(OUT/'utility_trace.json',data,True)
