"""Extract numeric local points for CE-6. Point interpretation is a hypothesis."""
import json,sys
from pathlib import Path

def points(data):
    out={'source':data['version'],'contacts':{},'muzzles':{}}
    for key,a in data['actors'].items():
        for e in a['events']:
            if e.get('event')!='OnAttack':continue
            local=e.get('local',{})
            if key.startswith('enemy_') and '1' in local:
                out['contacts'][key]=local['1']
            if e.get('mode')=='Front' and '2' in local and e['animation'] in ('Attack_B','Skill_2_B_Loop','Attack'):
                out['muzzles'].setdefault(key,{})[e['animation']]=local['2']
    if len(out['contacts'])!=5 or len(out['muzzles'])!=2:raise ValueError(out)
    return out

if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_text('utf8'))
    Path(sys.argv[2]).write_text(json.dumps(points(data),indent=1)+'\n','utf8')
