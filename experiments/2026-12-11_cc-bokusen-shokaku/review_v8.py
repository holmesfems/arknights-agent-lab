"""Generate initial operator-matched review anchors for a recorded JP run."""
import sys, hashlib, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from compare_runs import CC,DEFAULT,Movie,check,CATEGORIES
# Only align operations in the same order. Alternative sequences use notes.
KEYS=[
    ('a0',288),('a14',650),('a20',777),('first_stamp',1086),
    ('kal',1218),('mantra',1347),('kal_s2',1398),('cat',1468),
    ('cat_field',1529),('mantra_s3',1600),('ines_s2',1682),('after_burst',1757),
    ('pre2',2071),('asc',2102),('asc_s2',2148),('cat2',2521),
    ('knife3',2907),('camp',2970),('kal2',3144),('ines4',3293),('ines_out',3599),
    ('bag2',3658),('cat3',3879),('bag3',3920),('m2',4251),('as2',4472),
    ('bag_ret',4575),('myrtle2',4627),('flag2',4672),('mantra_ret',4783),
    ('ethan',4821),('flag_ret',4990),('ash2',5226),('ash_s3',5261),
    ('ethan_s2',5558),('knife4',5705),('kal3',5860),('cat4',6060),
    ('compare5',6379),('ash_exit2',6442)]
def prepare(name,extra=()):
    assert name.isalnum()
    m=[Movie(DEFAULT),Movie(CC/f'film/{name}/battle.mp4')]
    ident=[(str(v.path),v.path.stat().st_size,v.path.stat().st_mtime_ns) for v in m]
    key=hashlib.sha256(repr(ident).encode()).hexdigest()[:12]
    folder=CC/'reviews'/key
    folder.mkdir(exist_ok=True,parents=True)
    state=dict(revision=1,sources=[str(v.path)for v in m],anchors=[],notes=[])
    log=m[1].path.with_name('index.jsonl')
    index={r['id']:r for r in map(json.loads,log.read_text(encoding='utf8').splitlines()) if 'wall_s' in r}
    for event,ref in KEYS:
        r=index.get(event)
        if not r or r.get('error'):continue
        at=m[1].nearest(r['wall_s'])
        if state['anchors'] and at<=state['anchors'][-1][1]:continue
        state['anchors'].append([ref,at])
    for event,cn,kind,x,y,message in extra:
        at=[cn,m[1].nearest(index[event]['wall_s'])]
        state['notes'].append(dict(at=at,kind=CATEGORIES[kind],pins=[[x,y]]*2,
            text=message,seconds=[round(v.time(n),5) for v,n in zip(m,at)]))
    check(state,m)
    path=folder/'review.json'
    if not path.exists():
        with path.open('x',encoding='utf8') as f:json.dump(state,f,ensure_ascii=False,indent=2)
    for v in m:v.cap.release()
    print(key,len(state['anchors']),len(state['notes']))
    return path

if __name__=='__main__':prepare(sys.argv[1])
