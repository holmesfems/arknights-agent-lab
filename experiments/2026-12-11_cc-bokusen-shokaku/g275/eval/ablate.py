"""Exploratory after the primary lock. Never evaluates the new ice panel."""
import os,sys
from score import ev, HERE, LAB, PANELS
os.environ.pop('G275_MODEL',None)
sys.path.insert(0,str(HERE.parent))
import battle

B=dict(interval_slow=False,shadow_seconds=0,base_transfer=False,paired_slow=1)
DEV={
    'B':B,
    'B + stone_layers=2':dict(B,stone_layers=2),
    'B + paired_slow':dict(B,paired_slow=.075),
    'B + interval_slow':dict(B,interval_slow=True),
    'C':{},
    'C - paired_slow':dict(paired_slow=1),
    'C - interval_slow':dict(interval_slow=False),
    'C - base_transfer':dict(base_transfer=False),
    'C - radial':dict(radial=False),
    'C - unlimited':dict(unlimited=False),
    'C - radial - unlimited':dict(radial=False,unlimited=False),
    'C - surface':dict(stage=dict(swim_rule='reachable')),
    'C - wall':dict(stage=dict(wall_hp=0,wall_block=1)),
    'C + cage_print':dict(cage_print=True),
}
SILVER={'C':{},'C - shadow':dict(shadow_seconds=0),
        'C - ash_trait':dict(ash_trait=False),'C - transfer':dict(base_transfer=False),
        'C - both':dict(base_transfer=False,ash_trait=False),'B':B,
        'B + transfer':dict(B,base_transfer=True)}

def run(panel,mods):
    d=PANELS[panel]
    obs=ev.observations(d)
    rows,film,audit={},{},{}
    for k,points in obs.items():
        if panel=='secondary' and not k.startswith('silver_'):
            continue
        plan=ev.read(d/(k+'.json'))
        if k=='D02':
            e,=[e for e in plan['events'] if e.get('value')=='ReleaseCage']
            e['pos']=[6,3]
        plan.update(model={a:b for a,b in mods.items() if a!='stage'},stage=mods.get('stage',{}))
        end=max(max(points),plan['events'][-1]['t'])
        strict=battle.simulate(plan,end)
        times=set(points)|{t for t,_,_ in ev.PRESENCE.get(k,[])}|{36.8}
        r=battle.simulate(plan,max(180,end),True,times)
        assert r['metrics'],r['errors']
        frames={f['t']:f for f in r['frames']}
        rows[k]=[(t,x,[frames[t][f] for f in ev.FIELDS]) for t,x in points.items()]
        if panel=='development':
            film[k]=ev.movie(k,r)
        audit[k]=dict(first_error=strict['errors'][:1],valid=strict['valid'],leak=r['metrics']['cause'],
                      ash_hp=frames[36.8]['units'].get(battle.ASH,{}).get('hp'),
                      first_diff=next(((t,x,y) for t,x,y in rows[k] if x[0]!=y[0]),None))
    return dict(mods=mods,summary=ev.aggregate(rows)['all']['micro'],metrics=ev.movies(film.values()),
                valid=sum(x['valid'] for x in audit.values()),audit=audit)

if __name__=='__main__':
    panel=sys.argv[1]
    variants={'development':DEV,'secondary':SILVER}[panel]
    result={k:run(panel,v) for k,v in variants.items()}
    if panel=='development':
        for k in ('B','C'):
            expected=ev.read(HERE/(k+'_'+panel+'.json'))
            assert result[k]['summary']==expected['metrics']['battle']['all']['micro']
            assert result[k]['metrics']==expected['video']
    ev.OUT=HERE
    ev.save('ablate_'+panel+'.json',result)
    for k,r in result.items():
        hp=next((v['ash_hp'] for n,v in r['audit'].items() if n.startswith('silver_16')),None)
        print(k,*r['summary'].values(),r['valid'],r['metrics']['leak_mae']['mean'],hp)
