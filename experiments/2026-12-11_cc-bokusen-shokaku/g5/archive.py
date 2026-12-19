"""Local, read-only adapter for completed G3 captures."""
from pathlib import Path
import sys, json
from unittest.mock import patch

OUT = Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent/'r6'))
import convert
from engine import Model, read, HERE
FILM = convert.FILM

def save(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=1,allow_nan=False)+'\n','utf8')

def archive(name):
    parts = [FILM/name,*sorted(FILM.glob(name+'[a-z]'))]
    actions = convert.ACTIONS.copy()
    for p in parts:
        for g in read(p/'plan.json')['steps']:
            key = g['id']
            xy = g.get('tx'), g.get('ty')
            if key in ('drone','second_drone','third_drone'):
                pos = {(1033,209):[6,0],(747,320):[3,1],(762,222):[3,0]}.get(xy)
                if pos:
                    actions[key] = dict(convert.ACTIONS['drone'],pos=pos)
                elif key not in convert.ACTIONS:
                    raise ValueError((p,key,xy))
            if g['op']=='withdraw_token':
                spec = {(966,426):('ReleaseCage',[6,3]),(1044,196):('RemoveStone',[7,0])}.get((g['x'],g['y']))
                if spec:
                    actions[key] = dict(op='device',value=spec[0],pos=spec[1],cost=0)
    captured = {}
    with patch.dict(convert.ACTIONS,actions), patch.object(convert,'save',lambda k,v,*_:captured.update({k.split('/')[0]:v})):
        convert.convert(name,parts)
    logs = captured['logs']
    if any(o['status']=='unmapped' for o in logs['stream']):
        raise ValueError('Unmapped gesture')
    return captured['inputs'], logs

