"""Run 'plan', then 'seal' after source lock, then 'open' ONCE to extract ice."""
import sys
from collections import Counter
from reserve import HERE, LAB, OLD, ATTEMPTS, digest, json
sys.path.append(str(LAB/'g25_next'))
import secondary as s

BASE = HERE/'reserved.json'
PRIOR = HERE/'exclusions.json'
LOCK = HERE/'seal.json'
OUT = HERE/'ice'
read = s.read

def exclusive(path,obj):
    with path.open('x',encoding='utf8') as f:
        json.dump(obj,f,indent=1,ensure_ascii=False)

def plan():
    docs = ''.join(p.read_text(encoding='utf-8-sig',errors='replace')
                   for p in LAB.glob('**/*') if p.suffix in ('.md','.py') and 'g275' not in p.parts)
    videos = [p for p in ATTEMPTS.parents[1].glob('*.mp4') if p.name in docs]
    ice = {p.name:read(p) for p in LAB.glob('ice*.json') if isinstance(read(p),dict)}
    audits = {}
    assert read(BASE)['source']==digest(OLD)
    for k,files in read(BASE)['include'].items():
        p = read(ATTEMPTS/k/'plan.json',files['plan.json'])
        linked = [fn for fn,q in ice.items() if q.get('steps')==p['steps']]
        for step in p['steps']:
            s.operation(step,0,s.LOAD)
        for f,h in files.items():
            if f=='plan.json':
                continue
            t = (ATTEMPTS/k/f).stat().st_mtime
            near = sorted(v.name for v in videos if abs(v.stat().st_mtime-t)<=300)
            audits[k+'/'+f] = dict(local=linked,near=near,eligible=not(linked or near))
    print(Counter(r['eligible'] for r in audits.values()))
    exclusive(PRIOR,audits)

def setup():
    s.LEAVE.update(out_ines='イネス',leave_mu='ミュルジス',bye_mu='ミュルジス')
    s.DEPLOY.update(ines_gate=('イネス',12),ines_return=('イネス',12))
    s.DEVICES.update(clone_mag='Copy',lift5='RemoveStone',lift6='RemoveStone',lift31='RemoveStone')
    s.SELECT.update(lift5=(5,0),lift6=(6,1),lift31=(3,1),release_middle=(6,3))
    for tile,points in {
        (5,2):[(944,373),(944,375)], (3,2):[(746,395),(747,398),(744,396),(747,397)],
        (5,0):[(945,212),(945,207),(945,210),(945,211)],(4,2):[(844,374),(844,373)],
        (3,3):[(742,467),(742,465),(740,469),(741,467)],
        (3,1):[(747,321),(747,319),(747,315)],(1,2):[(548,387)],
        (6,2):[(1033,370)]
    }.items():
        s.TILES.update(dict.fromkeys(points,tile))
    s.TILES[745,392]=(3,2)

def manifest():
    files=[BASE,PRIOR,LAB/'g25_eval.py',LAB/'g25_next/secondary.py',LAB/'g25_next/lock.json',
           HERE/'panel.py',HERE/'score.py',HERE/'reserve.py',HERE/'design.md',HERE/'compare.py']
    for d in [LAB/'g25_next',HERE.parent]:
        files.extend(p for p in d.glob('battle*') if p.suffix in ('.py','.json'))
    return {p.relative_to(LAB).as_posix():digest(p) for p in files}

def extract():
    assert manifest()==read(LOCK)
    OUT.mkdir()
    inc=read(BASE)['include']
    known={r['rows_sha256'] for r in read(LAB/'g25_next/secondary/audit.json') if 'rows_sha256' in r}
    old=[read(d/'observed.json') for d in [LAB/'battle_plans', LAB/'g25_data/validation',
                                             LAB/'g25_data/holdout',LAB/'g25_next/secondary']]
    seen=[v['observations'] for fixture in old for v in fixture.values()]
    audit,obs={},{}
    for path,meta in sorted(read(PRIOR).items()):
        if not meta['eligible']:
            audit[path]='local script or cited video'
            continue
        key,fn=path.split('/')
        p=read(ATTEMPTS/key/'plan.json',inc[key]['plan.json'])
        payload,reason=s.prefix(read(ATTEMPTS/path,inc[key][fn]),p['steps'],s.LOAD)
        if reason:
            audit[path]=reason
            continue
        plan,actual,fp=payload
        rows=actual['observations']
        if fp in known or rows in seen:
            audit[path]='duplicate successful prefix'
            continue
        known.add(fp)
        seen.append(rows)
        name='ice_'+key+'_'+fn[:-5]
        audit[path]='included'
        exclusive(OUT/(name+'.json'),plan)
        obs[name]=actual
    exclusive(OUT/'observed.json',obs)
    exclusive(OUT/'audit.json',audit)
    print(Counter(audit.values()))

if __name__=='__main__':
    setup()
    task,=sys.argv[1:]
    if task=='plan':
        plan()
    elif task=='seal':
        exclusive(LOCK,manifest())
    elif task=='open':
        extract()
    elif task=='verify':
        assert manifest()==read(LOCK)
        print(digest(LOCK))
    else:
        raise ValueError(task)
