import sys, json
from pathlib import Path
ROOT=Path(sys.argv[2]).resolve(); which=sys.argv[1]
if which=='A':
    sys.path.insert(0,str(ROOT/'g25_next')); sys.path.insert(1,str(ROOT)); import battle as eng
else:
    sys.path.insert(0,str(ROOT/'g275')); sys.path.insert(1,str(ROOT)); import shoal; eng=shoal.engine
r=eng.simulate(eng.load('water8'),130,True)
for e in r['log']:
    s=json.dumps(e,ensure_ascii=False)
    if 105<=e['t']<=126 and ('水影' in s) and e['event'] in ('hit','death','kill','remove','spawn','block','down'):
        print(e['t'],e['event'],{k:v for k,v in e.items() if k in('source','target','name','unit','dmg','damage','amount','hp')})
