"""Offline paired replay. Run one engine per process from the experiment directory."""
from pathlib import Path
from time import perf_counter
import argparse,os,sys,json,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LEGACY=ROOT/'g275/eval'
sys.path.extend([str(ROOT),str(LEGACY)])
from score import PANELS,ev,digest
from compare import paired
from g25_freeze import verify

def save(name,value):
    (HERE/name).write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')

def engine(model):
    os.environ.pop('G275_MODEL',None)
    folder={'A':'g25_next','Q':'g275','R':'g28'}[model]
    sys.path.insert(0,str(ROOT/folder))
    if model=='A':
        import battle as eng
    else:
        import shoal as eng
    assert Path(eng.__file__).resolve().parent==ROOT/folder
    core=getattr(eng,'engine',sys.modules.get('battle',eng))
    assert Path(core.__file__).resolve().parent==ROOT/folder
    return eng

def sources(ver):
    path=ROOT/{'A':'g25_next','Q':'g275','R':'g28'}[ver]
    files=[p for p in path.iterdir() if p.name.startswith('battle') or p.name in ('shoal.py','detectors.py','inscription.py','prts_model.py')]
    return {p.name:digest(p) for p in files if p.is_file()}

def plan_for(folder,label,right=True):
    p=ev.read(folder/(label+'.json'))
    # The one input correction predates the new model. No observed outcomes are passed.
    if label=='D02' and right:
        a,=[a for a in p['events'] if a.get('value')=='ReleaseCage']
        assert a['pos']==[5,3]
        a['pos']=[6,3]
        assert p==ev.read(ROOT/'g275/D02_right.json')
    return p

WINDOWS=[29.1,31.1,33.2,36.8,39,42.4,94.3,112,116,117.3,119.5,119.6,119.65,120.2,121,122.05,122.32,123.31,125.5,133,135.9,140,145.8,149.5,154,155,160.6,164.03]
def details(run,strict):
    # Keep the active set at fixed clocks, including hidden units, and event histories.
    checks={}
    for f in run['frames']:
        if f['t'] not in WINDOWS:continue
        checks[str(f['t'])]=dict(as_of=f['as_of'],kills=f['kills'],hp={n:u['hp'] for n,u in f['units'].items()},
            enemies={i:[e['name'],e['pos'],e['hp'],e['block'],e['hidden'],e['paralysis']] for i,e in f['enemies'].items()},
            glyphs=f['stage']['glyphs'])
    return dict(checks=checks,strict_log=[e for e in strict['log'] if e['event'] in ('leak','death','skill')],
        episodes=[e for e in run['log'] if e['event'] in ('spawn','capture','kill','death','leak','skill','burst','paralyze','cancel')
                   or (e['event']=='hit' and isinstance(e['source'],int))],
        movement=[e for e in run['stage_events'] if e['op'] in ('surface','swim','dive','write','steal')])

def run_one(eng,p,k,actual,dev,save_checks=True,hz=10):
    end=max(max(actual),p['events'][-1]['t'])
    strict=eng.simulate(p,end,samples=actual,hz=hz)
    sample=set(actual)|{t for t,n,v in ev.PRESENCE.get(k,[])}
    if save_checks:sample.update(WINDOWS)
    r=eng.simulate(p,max(end,180),True,sample,hz)
    frames={f['t']:f for f in r['frames']}
    assert sample<=frames.keys(),(k,r['errors'][:2])
    stop=min([x['t'] for x in strict['errors']]+[end+1])
    def point(f):
        return [f['t'],actual[f['t']],[f[x] for x in ev.FIELDS]]
    rows=[point(frames[t]) for t in sorted(actual)]
    prefix=[point(f) for f in strict['frames'] if f['t'] in actual and f['t']<stop]
    trial=dict(valid=strict['valid'],strict_outcome=strict['outcome'],end=end,first_error=strict['errors'][:1],
               first_invasion=r['metrics']['cause'],diagnosis_errors=r['errors'],movie=ev.movie(k,r) if dev else {})
    if save_checks:
        start=perf_counter()
        eng.simulate(p,165,True,hz=hz)
        trial['seconds165']=perf_counter()-start
    return trial,rows,prefix,details(r,strict) if save_checks else {}

def report_panel(eng,ver,panel,folder):
    obs=ev.observations(folder)
    data={}; rows={'battle':{},'strict_prefix':{}};plans={}; detail={}
    for k,c in obs.items():
        plans[k]=plan_for(folder,k)
        t,b,s,d=run_one(eng,plans[k],k,c,panel=='development')
        data[k]=t; rows['battle'][k]=b;rows['strict_prefix'][k]=s;detail[k]=d
        if ver=='A' and k=='D02':
            old=run_one(eng,plan_for(folder,k,False),k,c,True)
            base=ev.read(LEGACY/'A_development.json')
            for name,a in zip(rows,old[1:3]):assert base['rows'][name][k]==a
    r=dict(engine=ver,split=panel,sources=sources(ver),trials=data,rows=rows,
        valid=ev.summary(int(t['valid']) for t in data.values()),speed=ev.summary(t['seconds165'] for t in data.values()),
        metrics={k:ev.aggregate(v) for k,v in rows.items()},ranking={k:ev.pairs(v) for k,v in rows.items()},
        video=ev.movies([v['movie'] for v in data.values()] if panel=='development' else []))
    r['pairs']=paired(r,plans,'battle')
    # Independent replays must reproduce historical rows exactly (D02 corrected for A).
    if ver!='R':
        prefix='AR' if ver=='A' and panel=='development' else ver
        prev=ev.read(LEGACY/f'{prefix}_{panel}.json')
        for key in rows:assert prev['rows'][key]==rows[key],(panel,key)
        for key in ('video','valid'):assert prev[key]==r[key],(panel,key)
        for k,v in data.items():
            for key in ('first_error','valid','strict_outcome','first_invasion'):
                assert json.loads(json.dumps(v[key]))==prev['trials'][k][key],(k,key)
    print(ver,panel,r['valid'],r['metrics']['battle']['all']['micro'],r['video']['leak_mae'],flush=True)
    save(f'{ver}_{panel}.json',r)
    save(f'{ver}_{panel}_details.json',detail)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('version',choices=['A','Q','R'])
    ap.add_argument('panels',nargs='*')
    a=ap.parse_args()
    verify()
    before=sources(a.version)
    eng=engine(a.version)
    for name in a.panels or PANELS:
        report_panel(eng,a.version,name,PANELS[name])
        assert sources(a.version)==before,'engine changed during replay'

