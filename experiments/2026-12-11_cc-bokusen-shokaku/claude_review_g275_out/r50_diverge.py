"""First kill/DP divergence vs. the Run 50 recording, per ablation arm (seed 27597)."""
import sys, os, json
sys.path.insert(0, os.getcwd())
from model import inputs, battle
from study import assess
from g275.detectors import detectors
mode=sys.argv[1]
if mode in('det','det_nocamp'): battle.Stage=detectors(battle.Stage)
opts={}
if mode=='camp': opts['p']=dict(inputs(),stage=dict(glyphs=[dict(pos=[9,2],value='Camp')]))
if mode=='det_nocamp': opts['p']=dict(inputs(),stage=dict(glyphs=[dict(pos=[9,2],value='Empty')]))
r=assess('C',27597,**opts)
rows=r.get('rows') or []
first=[x for x in rows if abs(x[1][0]-x[2][0])>=2][:1]
firstdp=[x for x in rows if abs(x[1][1]-x[2][1])>=5][:1]
print(json.dumps(dict(mode=mode,end=r['end'],kills=r['kills'],first_kill_gap2=first,first_dp_gap5=firstdp,
   sample=[x for x in rows if 30<=x[0]<=62][:12]),ensure_ascii=False))
