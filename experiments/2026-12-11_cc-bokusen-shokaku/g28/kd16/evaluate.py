"""Re-run known inputs and fixed plans with R5, without changing frozen scores."""
import sys,json
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parent
sys.path[:0]=[str(root),str(root/'eval'),str(root/'plans')]
import replay,shoal,study
from assess import PANELS,plan_for,ev,run_one
timed='--additive-only' not in sys.argv
periodic=timed and '--r3' not in sys.argv
returns=periodic and '--r4' not in sys.argv
replay.install(timed=timed,periodic=periodic,returns=returns)
study.engine=shoal
summary={'model':replay.TIMED if timed else replay.ADDITIVE,'panels':{},'plans':{}}
allrows={}
for group,path in PANELS.items():
    prev=ev.read(root/'eval'/f'R_{group}.json')
    rows={}
    trials={}
    for k,obs in ev.observations(path).items():
        trial,rows[k],_,_=run_one(shoal,plan_for(path,k),k,obs,group=='development',False)
        trials[k]={key:trial[key] for key in ('valid','first_error','first_invasion')}
        trials[k]['old']=prev['trials'][k]['valid']
        assert [(t,x) for t,x,y in rows[k]]==[(t,x) for t,x,y in prev['rows']['battle'][k]]
    allrows.update(rows)
    summary['panels'][group]=dict(trials=trials,metrics=ev.aggregate(rows)['all']['micro'])
    if group=='validation':summary['pairs']=ev.pairs(rows)
if returns:summary['fish']=replay.FISH_TIMING
if timed:summary['timing']=replay.POLL if periodic else replay.PROFILE
summary['metrics']=ev.aggregate(allrows)['all']['micro']
for name in ['swap','center','decoy']:
    p=ev.read(root/'plans'/f'{name}.json')
    summary['plans'][name]={}
    for h in (10,20,30):
        r=shoal.simulate(p,210,hz=h)
        summary['plans'][name][h]=shoal.brief(r)
for name in ['single','pair']:
    r=shoal.simulate(ev.read(root/'plans'/f'{name}.json'),43,samples=[32.5,34.5])
    a,b=[f['enemies']['0']['pos'][0] for f in r['frames'][:2]]
    summary[name]=round((b-a)/2,5)
(out/('R5.json' if returns else 'R4.json' if periodic else 'R3.json' if timed else 'R2.json')).write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
print(summary['metrics'],summary['single'],summary['pair'])
