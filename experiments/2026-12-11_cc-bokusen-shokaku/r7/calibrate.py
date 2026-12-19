"""Goal 5.1. Compare strict replays with separate diagnostic observations."""
from model import OUT,Model,r6,json
from collections import Counter
from statistics import mean
from copy import deepcopy

SCENARIOS={
    'field':{},'splash13':{'nerve_splash':1.3},
    'entry':{'cage_entry':True},'first_ready':{'first_interval':0},
    'no_cancel_pause':{'cancel_pause':0},
    'carry_attack':{'reset_on_skill':False},
    'three_hits':{'contract_cage':False},
    'no_queue':{'no_jump_queue':True},
    'no_refresh_pull':{'cage_spread':0},
    'splash13_three':{'nerve_splash':1.3,'contract_cage':False}}
SAMPLES=[94.5,109.58,114.45,117.27,119.44,130,140.12,141.32,154.44,165,175]
def study(plan,cfg):
    s=Model(plan)
    s.cfg.update(cfg)
    result=s.run(175)
    b=Model(plan,True)
    b.cfg.update(cfg)
    r=b.run(175,SAMPLES)
    first=next((e for e in r['stage_events'] if e['op']=='dive' and e['t']>=105),None)
    return dict(strict=result['outcome'],through=s.t,error=s.errors[:1],leak=s.leaks[:1],
                diagnostic_errors=[(e['t'],e['reason']) for e in b.errors],
                diagnostic_leak=b.leaks[:1],dive=first,
                captures=[(e['t'],e['pos'],e['ids']) for e in b.log if e['event']=='capture' and 105<=e['t']<120],
                samples=[dict(t=f['t'],dp=f['dp'],kills=f['kills'],life=f['life'],
                              mid=f['units'].get('彷徨の檻@6,3',{}).get('hp'),
                              fish=[(e['pos'],e['hidden']) for e in f['enemies'].values()
                                    if e['name']=='浪裏玄跳' and e['pos'][0]<8])
                         for f in r['frames']])

def compare(name):
    p=r6.read(OUT/'observed'/(name+'.json'))
    audit=r6.read(OUT/'observed'/(name+'.audit.json'))
    variants={}
    for key,cfg in SCENARIOS.items():
        variants[key]=study(p,cfg)
    raw=deepcopy(p)
    for row in audit['audit']:
        for i,t in zip(row['indices'],row['raw']):
            raw['events'][i]['t']=t
    variants['raw']=study(raw,{}) if raw!=p else variants['field']
    return variants

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    names=[p.stem for p in sorted((OUT/'observed').glob('G3A??.json'))]
    with ProcessPoolExecutor(max_workers=3) as pool:
        results=dict(zip(names,pool.map(compare,names)))
    (OUT/'calibration.json').write_text(json.dumps(results,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    for k in ['raw',*SCENARIOS]:
        a=[v[k] for v in results.values()]
        print(k, [round(v['through'],2) for v in a], 'mid117',sum(v['samples'][3]['mid'] is not None for v in a),
              'mid119',sum(v['samples'][4]['mid'] is not None for v in a),'Dclear',sum(not any(q==[4,3] and hidden for q,hidden in v['samples'][3]['fish']) for v in a))

