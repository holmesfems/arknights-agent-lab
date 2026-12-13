"""Post-hoc P fish contrasts. Only the two development observations."""
from plus import HERE,ev,digest
import prts_model as p
variants={
    'P':{},
    'small':dict(model=dict(dive_radius=.3)),
    'surface':dict(stage=dict(swim_rule='surface')),
    'wait':dict(stage=dict(fish_contention='wait')),
    'adjacent':dict(stage=dict(adjacent_vacancy=True)),
    'C+ fish':dict(model=dict(dive_radius=.3),stage=dict(swim_rule='surface',fish_contention='wait',adjacent_vacancy=True)),
    'base':dict(model=dict(base_transfer=True))
}
result={}
for lab in ['water8','D02']:
    plan=p.load(lab)
    if lab=='D02':
        e,=[e for e in plan['events'] if e.get('value')=='ReleaseCage']
        e['pos']=[6,3]
    for k,mods in variants.items():
        r=p.simulate(dict(plan,**mods),180,True)
        leak=r['metrics']['cause']
        i=leak['id'] if leak else None
        result.setdefault(lab,{})[k]=dict(leak=leak,options=mods,first=r['errors'][:1],
            route=[v for v in r['stage_events'] if v.get('id')==i],
            spawn=[v for v in r['log'] if v['event']=='spawn' and v['id']==i])
        print(lab,k,leak)
ev.OUT=HERE
ev.save('P_fish.json',dict(sha=digest(HERE.parent/'prts_model.py'),data=result))
