"""Post-hoc diagnostic evidence for ice. Read only after scoring."""
import os,sys
from score import HERE,LAB,ev,PANELS
model=sys.argv[1]
assert model in ('A','C')
os.environ.pop('G275_MODEL',None)
sys.path.insert(0,str(HERE.parent if model=='C' else LAB/'g25_next'))
import battle
out={}
d=PANELS['ice']
for k in ev.observations(d):
    plan=ev.read(d/(k+'.json'))
    r=battle.simulate(plan,157,True)
    kills=[e for e in r['log'] if e['event']=='kill' and e['id']<57]
    detail=[e for e in r['log'] if 112<=e['t']<=141 and
            (e.get('target') in (7,9,11,'水影','彷徨の檻@6,3') or
             e.get('id') in (7,9,11) or e.get('name') in ('水影','彷徨の檻@6,3'))]
    out[k]=dict(kills=kills,detail=detail)
    print(k[:10],[(e['id'],e['t'],e['name'],e['source']) for e in kills[15:17]],
          [(e['t'],e['name']) for e in detail if e['event']=='death'])
ev.OUT=HERE
ev.save(model+'_onset.json',out)
