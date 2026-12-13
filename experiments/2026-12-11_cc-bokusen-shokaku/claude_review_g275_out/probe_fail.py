"""Independent probe of the failing legacy tests under A (g25_next) and Q (g275/shoal)."""
import sys, json, importlib
from pathlib import Path
ROOT=Path(sys.argv[2]).resolve()
which=sys.argv[1]
if which=='A':
    sys.path.insert(0,str(ROOT/'g25_next')); sys.path.insert(1,str(ROOT))
    import battle as eng
else:
    sys.path.insert(0,str(ROOT/'g275')); sys.path.insert(1,str(ROOT))
    import shoal; eng=shoal.engine
out={}
TOP=json.loads((ROOT/'review_goal2_out/audit_batch_top_plans.json').read_text(encoding='utf8'))[0]
for t in (175,200):
    r=eng.simulate(TOP,t)
    out[f'top_{t}']=dict(outcome=r.get('outcome'),valid=r.get('valid'),errors=r.get('errors',[])[:2],metrics=r.get('metrics'))
for name in ('water8','seven23','D02'):
    r=eng.simulate(eng.load(name),155,True)
    deaths=[ (e['t'],e.get('name') or e.get('unit')) for e in r['log'] if e['event'] in ('death','retreat','remove','down') and 'トラゴ' in json.dumps(e,ensure_ascii=False)]
    out[f'trag_{name}']=dict(alive='トラゴーディア' in r['frames'][-1]['units'],events=deaths[:4],valid=r.get('valid'),errors=r.get('errors',[])[:1])
print(json.dumps(out,ensure_ascii=False,indent=1,default=str))
