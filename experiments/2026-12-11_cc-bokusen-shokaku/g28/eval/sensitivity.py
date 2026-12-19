"""Post-hoc mechanism ablations. Inputs are the same for each switch."""
from assess import *
import itertools
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
VARIANTS={
 'default':{},'pause0':{'cancel_pause':0},'pause4':{'cancel_pause':4},
 'start0':{'first_interval':0},'all_starts':{'red_gate':False},
 'transfer_current':{'base_transfer':False},'shadow':{'shadow_seconds':1.25},
 'single_product':{'stone_layers':1},'flight_cap':{'paired_slow':.075},
 'single_floor':{'stone_layers':1,'paired_slow':0,'trap_radius':.5},
 'small_trigger':{'trap_radius':.5},
 'delay125':{'stone_delay':1.25},'delay140':{'stone_delay':1.4},
 'depth03':{'dive_radius':.3},'nerve13':{'nerve_splash':1.3},
 'nerve15':{'nerve_splash':1.5},'nerve17':{'nerve_splash':1.7},
 'ground1':{'ground_layers':1},'no_retaliate':{'retaliate_cancel':False},
 'ground_floor':{'ground_pair':0},
 'revisit':{'stage':{'previous_tie':False}},'drone':{'stage':{'drones_block':True}},
 '20hz':{},'30hz':{}}
def work(tag):
    eng=engine('R')
    hz={'20hz':20,'30hz':30}.get(tag,10)
    result={}
    for panel in ['development','ice','secondary']:
        folder=PANELS[panel]
        data={}; rows={}
        for k,c in ev.observations(folder).items():
            if panel=='secondary' and not k.startswith('silver_'):continue
            if tag not in ('default','transfer_current','shadow','20hz') and panel=='secondary':continue
            p=plan_for(folder,k)
            model=dict(VARIANTS[tag])
            p.update(stage=model.pop('stage',{}),model=model)
            end=max(max(c),p['events'][-1]['t'])
            strict=eng.simulate(p,end,hz=hz)
            r=eng.simulate(p,max(end,180),True,set(c)|{39,119.6,122.05,155},hz)
            frames={f['t']:f for f in r['frames']}
            assert r['metrics'] and frames,r['errors']
            rows[k]=[[t,x,[frames[t][field] for field in ev.FIELDS]] for t,x in c.items()]
            s=frames[119.6]['enemies']
            data[k]=dict(valid=strict['valid'],err=strict['errors'][:1],leak=r['metrics']['cause'],
                ash=frames[39]['units'].get('凛御シルバーアッシュ',{}).get('hp'),
                paralyzed=[i for i,e in s.items() if e['name']=='挟潮・来' and e['paralysis']],
                right=[i for i,e in s.items() if e['block']=='彷徨の檻@6,3'],
                shadow='水影' in frames[122.05]['units'],trag='トラゴーディア' in frames[155]['units'])
        if not data: continue
        result[panel]=dict(metrics=ev.aggregate(rows)['all']['micro'],data=data,valid=sum(t['valid'] for t in data.values()))
    return tag,result

if __name__=='__main__':
    before=sources('R')
    with ProcessPoolExecutor(4) as pool:
        results=dict(pool.map(work,VARIANTS))
    assert sources('R')==before,'engine changed'
    save('sensitivity.json',dict(variants=VARIANTS,sources=before,results=results))
    for tag,panels in results.items():
        d=panels['development'];w=d['data']['water8']
        print(tag,d['valid'],panels['ice']['valid'],d['metrics']['kill_mae'],w['shadow'],w['leak'] and w['leak']['t'])

