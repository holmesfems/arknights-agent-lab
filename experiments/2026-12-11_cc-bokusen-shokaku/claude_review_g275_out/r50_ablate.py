"""Independent 2x2 ablation: initial Camp (9,2) x C+ detectors, C model, Run 50."""
import sys, json, os
sys.path.insert(0, os.getcwd())
from model import inputs, battle
from study import assess
from g275.detectors import detectors
mode=sys.argv[1]; seeds=[int(s) for s in sys.argv[2].split(',')]
if 'det' in mode: battle.Stage=detectors(battle.Stage)
opts={}
if mode=="det_nocamp":
    opts["p"]=dict(inputs(),stage=dict(glyphs=[dict(pos=[9,2],value="Empty")]))
elif "camp" in mode:
    opts['p']=dict(inputs(),stage=dict(glyphs=[dict(pos=[9,2],value="Camp")]))
rows=[]
for s in seeds:
    r=assess("C",s,**opts)
    rows.append(dict(seed=s,prefix=r['prefix'],strict=r['strict'],kills=r['kills'],end=round(r['end'],2),exec=r['executed'],leak=[str(x)[:60] for x in r['leak']]))
print(json.dumps(dict(mode=mode,rows=rows),ensure_ascii=False))
