"""Replay a fixed muzzle in CE-6. No observation is used by the flight queue."""
import csv,json,sys
from pathlib import Path
from statistics import median
from math import ceil
from audit import observations
from central_audit import run_chart,SCAN
from event_audit import samples_from_log
from horn_audit import reviewed
from repeat import COUNTERS
from summon_audit import samples
from takeover import table
from tie_audit import OBS

PREVIOUS=dict(SCAN,reset_idle_scan=True)
FIXED=dict(PREVIOUS,volley_offset=1.,volley_lateral=.25)
RETRY=dict(FIXED,same_tick_operators=True)
PROJECTED=dict(RETRY,height_planar=.5,s2_offset=.71)
OPTIONS={'previous':PREVIOUS,'fixed':FIXED,'retry':RETRY,
         'height_only':dict(RETRY,height_planar=.5),'offset_only':dict(RETRY,s2_offset=.71),
         'projected':PROJECTED,'minus005':dict(PROJECTED,s2_offset=.705),
         'plus005':dict(PROJECTED,s2_offset=.715),
         'complement':dict(PROJECTED,height_planar=3**.5/2)}

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def assess(opts,folder,placement):
    runs={j:run_chart(opts,placement,j) for j in [0,1,3]}
    if any(e['event']=='invalid' for r in runs.values() for e in r['log']):raise ValueError('invalid action')
    log=runs[0]['log']
    details=[]
    def add(video,k,i,t,p):
        details.append([video,k,i,t,p,None if p is None else p-t])
    def kills(log):return [e['frame'] for e in log if e['event']=='kill']
    def hud(video,log,refs):
        seq=kills(log)
        visible={i+1:t for i,t in enumerate(seq) if i+1==len(seq) or seq[i+1]!=t}
        for n,t in refs:add(video,'hud',n,t,visible.get(n))
        return visible
    hud(1,log,[(n,f) for _,f,n in observations()])
    times=json.loads((folder/'v6/CE6-repeat.json').read_text('utf8'))['observations']['kill']
    hud(2,log,zip(COUNTERS,times,strict=True))
    for rep in [0,1]:
        for j,r in enumerate(samples(log,rep),1):add(rep+1,'summon',j,r[3],r[4])
    events=list(samples_from_log(log))
    for k,n,group,t,p,*_ in events:
        add(1,k,str(group)+'/'+str(n),t,p)
    def shots(log):
        return {name:[e for e in log if e.get('name')=='horn' and e['event'] in kinds]
                for name,kinds in [('muzzle',('launch',)),('blast',('impact','ground_impact'))]}
    same=shots(log)
    for i,g,early,ammo,impact in reviewed(True):
        x=same['muzzle'][i-1]['frame']
        y=same['blast'][i-1]['frame']
        add(2,'muzzle_light',i,early,x)
        add(2,'horn_launch',i,early if ammo is None else ammo,x)
        add(2,'horn_impact',i,impact,y)
    third=runs[1]['log']
    t3=shots(third)
    t3['staff']=[e for e in third if e['event']=='launch' and e['name']=='ling']
    t3['counter']=[e for e in third if e['event']=='kill' and e['count'] in COUNTERS[:-2]]
    for row in read(folder/'central/pre_takeover.csv'):
        k=row['signal'];n=int(row['ordinal'])
        if k=='ammo':continue
        if k=='flight':p=t3['blast'][n-1]['frame']-t3['muzzle'][n-1]['frame']
        else:p=t3[k][n-1]['frame']
        add(3,k,n,float(row['alt_F']),p)
        add(3,k+'_dp',n,float(row['observed_F']),p)
    late=table(dict(events=[e for e in third if e['frame']>=5000]))
    for k,seq in late.items():
        obs=[float(r['observed_F']) for r in read(folder/'holdout/takeover.csv') if r['signal']==k]
        for j,(t,p) in enumerate(zip(obs,seq,strict=True),1):add(3,'late_'+k,j,t,p)
    fourth=runs[3]['log']
    rows=read(folder/'keep_summon/result.csv')
    hud(4,fourth,[(int(r['resolved']),float(r['observed_F'])) for r in rows if r['resolved']!='leak'])
    add(4,'leak',1,float(rows[-1]['observed_F']),runs[3]['frame'])
    metrics={}
    for vid,k in sorted({tuple(r[:2]) for r in details}):
        errors=[r[-1] for r in details if r[:2]==[vid,k]]
        a=sorted(abs(e) for e in errors if e is not None)
        metrics[f'{vid}_{k}']=dict(n=len(errors),within1=sum(e<=1 for e in a),
            missing=len(errors)-len(a),median=median(a) if a else None,
            p90=a[ceil(len(a)*.9)-1] if a else None,maximum=max(a,default=None))
    return dict(settings=opts,placement=placement,metrics=metrics,
        outcomes={j:[r[k] for k in ('kills','leaks','frame')] for j,r in runs.items()},
        incorrect_lanes=[n for n,y in OBS.items() if same['muzzle'][n-1]['pos'][1]!=y],
        blasts=[e for e in log if e['event']=='blast']),details

def run(folder,out):
    out.mkdir(exist_ok=True,parents=True)
    reports={}
    details=[]
    for label,opts in OPTIONS.items():
        r,rows=assess(opts,folder,22)
        reports[label]=r
        details.extend([[label,*x] for x in rows])
        print(label,[r['metrics'][k]['within1'] for k in ('1_hud','2_hud','1_horn_launch',
               '1_horn_impact','2_horn_impact','1_ling_launch','1_summon','3_blast','4_hud')])
    (out/'metrics.json').write_text(json.dumps(reports,indent=2),'utf8')
    with (out/'events.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows([['model','video','signal','ordinal','observed','prediction','error'],*details])
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

