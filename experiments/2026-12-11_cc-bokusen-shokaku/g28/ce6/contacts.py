"""Read only numeric enemy collision values from a stopped MuMu image."""
import sys,json
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,'g28/motion')
import enemy_colliders as db
def collect(objects,keys):
    roots={o.path_id:o.peek_name() for o in objects if o.type.name=='GameObject' and o.peek_name() in keys}
    rows=db.collect(objects,keys)
    for obj in objects:
        if obj.type.name!='MonoBehaviour':continue
        data=obj.read_typetree()
        actor=roots.get(data['m_GameObject']['m_PathID'])
        if actor is None:continue
        params={k:v for k,v in data.items() if k.startswith('_') and isinstance(v,(int,float)) and
                any(w in k.lower() for w in ('radius','delay','speed','move','width','block','interval','size','range'))}
        if params:rows.setdefault(actor,[]).append(params)
    return rows

if __name__=='__main__':
    roster=json.loads(Path(__file__).with_name('stage.json').read_text('utf8'))['enemies']
    db.f=SimpleNamespace(battle=SimpleNamespace(DATA=dict(enemies=roster)))
    db.open_image(sys.argv[2])
    data=db.scan(collect)
    if set(data['actors'])!=set(roster):raise ValueError('incomplete roster')
    Path(sys.argv[1]).write_text(json.dumps(data,sort_keys=True,indent=1)+'\n','utf8')
    for k,rows in data['actors'].items():print(k,rows)
