"""Prospective test: let autoplay run up to takeover, then leave skills alone."""
import json,sys,hashlib
from pathlib import Path
from combat import CE,ROOT

def prefix(skip=1,**opts):
    battle=CE(**opts)
    steps=sorted((f,op,arg) for f,actions in battle.actions.items() for op,arg in actions if op!='spawn')
    if skip not in range(4):raise ValueError('unexpected takeover window')
    omitted=steps[len(steps)-skip:]
    for f,op,arg in omitted:battle.actions[f].remove((op,arg))
    return battle,omitted

def predict(skip,**opts):
    battle,omitted=prefix(skip,**opts)
    result=battle.run_frames()
    log=result.pop('log')
    start=min([a['frame'] for a in battle.plan['deploy'] if a['key']=='baslin']+[f for f,op,arg in omitted])
    result.update(omitted=omitted,events=[e for e in log if e['frame']>=start-120
        and e['event']!='flight'])
    return result

if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
        [*ROOT.glob('*.json'),ROOT/'combat.py',ROOT/'stage.py',ROOT/'holdout.py',ROOT.parent/'battle.py',ROOT.parents[1]/'seven_stage.py']}
    data=dict(hashes=files,scenarios=[predict(i) for i in range(4)])
    with (out/'forecast.json').open('x',encoding='utf8') as f:
        json.dump(data,f,ensure_ascii=False,indent=1)
    for i,r in enumerate(data['scenarios']):print(i,r['kills'],r['leaks'],r['frame'])

