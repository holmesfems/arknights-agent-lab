"""Validate saved reports and R1 replays. No metrics enter predictions."""
import re,json,sys,hashlib
from pathlib import Path
import replay,shoal
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'eval'))
from assess import PANELS,plan_for
def read(path):return json.loads((here/path).read_text('utf-8-sig'))
for file in here.rglob('*.md'):
    for link in re.findall(r'\]\(([^)#]+)',file.read_text('utf8')):
        if '://' not in link:assert (file.parent/link).exists(),(file,link)
for p in here.rglob('*.json'):read(p)
for v in ['Q','R','S']:
    fish=read('fish_'+v+'.json')
    assert (fish['cases'],fish['pairs'],fish['permanent'],fish['order_changes'])==(363,156,93 if v=='Q' else 0,0 if v=='S' else 16)
for file in ['control_Q','control_R','baseline']:
    j=read('r50/'+file+'.json')
    rows=j['trials'] if 'trials' in j else [r for g in j['groups'].values() for r in g['trials']]
    print(file,len(rows),len({json.dumps({k:v for k,v in r.items() if k!='seed'},sort_keys=True) for r in rows}),len({(r['end'],r['kills'],r['strict']) for r in rows}))
    if file=='baseline':
        for path,h in j['hashes'].items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h,path
for file in here.glob('plans/[AQR]_*.json'):
    j=read(file)
    if 'hashes' not in j:continue
    path=here.parent/{'A':'g25_next','Q':'g275','R':'g28'}[file.name[0]]
    for k,v in j['hashes'].items():assert hashlib.sha256((path/k).read_bytes()).hexdigest()==v
print('Files OK')
if '--replay' in sys.argv:
    count=0
    replay.install(legacy=True)
    for group,folder in PANELS.items():
        for name,base in read('eval/R_'+group+'.json')['trials'].items():
            p=plan_for(folder,name)
            r=shoal.simulate(p,base['end'])
            assert [r['valid'],r['outcome']]==[base['valid'],base['strict_outcome']],name
            r=shoal.simulate(p,max(base['end'],180),True)
            assert json.loads(json.dumps(r['metrics']['cause']))==base['first_invasion'],name
            count+=1
    print(count,'R1 full-input status, outcome and diagnostic leak checks OK')
    assert count==38
