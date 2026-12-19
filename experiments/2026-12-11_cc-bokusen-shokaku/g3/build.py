"""Run from experiment directory. Retain measured UI gestures and DP guards."""
import json
from pathlib import Path

def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def save(p,v):
    Path('g3/'+p+'.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

base=read('seven-145.json')['steps']
ref={s['id']:s for s in base}
gate={s['id']:s for s in read('seven-gate140.json')['steps']}
sim=read('g28/plans/center.json')['events']
extra=read('g28/plans/decoy.json')['events']
assert extra[:39]==sim
steps=[dict(id='initial',op='until',cost=10,timeout=.4,expect=dict(deploy_left=9),shot='trace_initial')]
def add(key,**kw):
    steps.append(dict(ref[key] if key in ref else gate[key],**kw))
def wait(key,ms,cycle=None,low=None,target=None,**kw):
    row=dict(id=key,op='run',ms=ms,**kw)
    if cycle is not None:
        row['sync']=dict(cycle=cycle,range=[low,target],target=target)
    steps.append(row)

for s in base:
    if s['id']=='gain': break
    add(s['id'])
wait('gain',1250)
steps.append(dict(id='stone_dp1',op='until',cost=-3,timeout=2))
add('stone')
for k,ms in dict(after_print=1880,wait2=2430,gap3=4420,gap4=4420,before_trago=1120,gap5=3190,gap6=4420,blast=3850,pre_stone=2910).items():
    ref[k]['ms']=ms
for s in base[20:]:
    if s['id']=='mantra': break
    add(s['id'])
add('mantra')
wait('to_knife',1750,2,80,88)
add('knife_dp')
add('knife')
add('harvest',ms=2500)
add('mountain',shot='trace_wall')
add('charge_mantra',ms=5190)
add('mantra_s3')
wait('align99',3900,2,94,99.7,expect=dict(deploy_left=3))
wait('to_drone',9880,expect=dict(deploy_left=3))
add('drone',tx=750,ty=386)
wait('flock',3970,3,106,113.55,expect=dict(deploy_left=3))
add('wave2a')
wait('to_trago',3040)
add('trago_again')
wait('gap2b',1290)
add('wave2b')
wait('hold_ines',1450)
add('ines4',shot='trace_right')
wait('gap2c',2880)
add('wave2c')
wait('to_mag2',2210)
add('mag2')
wait('gap2d',2120)
add('wave2d')
wait('to_retire',520,expect=dict(deploy_left=3))
add('retire_ines')
wait('to5',3810)
add('wave2e',card_x=929)
wait('to6',4440)
add('wave2f')
wait('before_print',3350,3,131,139.1,shot='trace_before')
wait('after_stamp',2300,shot='trace_after')
wait('upper',5000,shot='trace_upper')
wait('observe',7000,shot='trace_end')
actual=[s for s in steps if s['op'] not in ('run','until')]
assert len(actual)==39 and len(set(s['id'] for s in steps))==len(steps)
for e,s in zip(sim,actual):
    assert e['op']==s['op'] or s['op']=='withdraw_token'
    assert e.get('facing')==s.get('dir',None) or s.get('dir')=='none'
save('mapping',[dict(prediction=e,gesture=s) for e,s in zip(sim,actual)]+[dict(decoy_only=e) for e in extra[39:]])
save('center',dict(name='870-jp-seven-g3',steps=steps))
