"""Independent HUD validation. All times are 30 Hz game frames."""
import csv,sys,json
from math import ceil
from statistics import median
from time import perf_counter
from combat import CE,ROOT
from pathlib import Path

def observations():
    with (ROOT/'observations.csv').open(encoding='utf-8-sig',newline='') as f:
        return [(int(r[0]),float(r[3]),int(r[6])) for r in csv.reader(f) if r[4]=='撃破表示更新']

def compare(options):
    start=perf_counter()
    c=CE(trace=False,**options)
    result=c.run_frames()
    elapsed=perf_counter()-start
    log=result.pop('log')
    kills=[e['frame'] for e in log if e['event']=='kill']
    rows=[]
    for video,f,n in observations():
        pred=kills[n-1] if n<=len(kills) else None
        rows.append((video,f,n,pred,None if pred is None else pred-f))
    # Hitting the nth threshold does not imply the HUD displayed n.
    visible={i+1 for i,f in enumerate(kills) if i+1==len(kills) or kills[i+1]!=f}
    observed={r[2] for r in rows}
    result.update(missing_updates=sorted(observed-visible),extra_updates=sorted(visible-observed),
                  displayed_within1=sum(r[2] in visible and abs(r[-1])<=1 for r in rows))
    errors=sorted(abs(r[-1]) for r in rows if r[-1] is not None)
    result.update(matched=len(errors),total=len(rows),median=median(errors) if errors else None,
        p90=errors[ceil(.9*len(errors))-1] if errors else None,
        within1=sum(e<=1 for e in errors),within5=sum(e<=5 for e in errors),
        first_over5=next((r[1] for r in rows if r[-1] is None or abs(r[-1])>5),None),
        deaths={e['name']:e['frame'] for e in log if e['event']=='death'},
        invalid=[e for e in log if e['event']=='invalid'],ms=round(elapsed*1000,2))
    return result,rows

if __name__=='__main__':
    cases={'baseline':{'baseline':True},'previous':{'motion':False},'before_contact':{'contact_model':False},
           'S1':{},'no_acquisition_wait':{'acquisition':0},
           'before_tracking':dict(tracking=False),'before_summon_scan':dict(summon_scan=False,horn_cycle=False),
           'v5':dict(horn_cycle=False),'shared_offset':dict(s2_local=False),
           'short_visibility':dict(horn_birth=(1,1)),'long_visibility':dict(horn_birth=(2,2)),
           'keep_clock_on_end':dict(reset_on_end=False),'ling_fixed_wait':dict(ling_cycle=False),
           'loss_at_launch':dict(cancel_on_loss=False),
           'summon_full_radius':dict(summon_margin=.1),'summon_center':dict(summon_margin=0),
           'summon_each_frame':dict(summon_period=1),'same_tick_retry':dict(retry_next_tick=False),
           **{f'scan_{i}':dict(scan_period=i) for i in range(1,6)},
           'no_contact_offset':dict(contact_offset=False),
           'accelerated':dict(tracking=False,acceleration=3.25,uniform_contact=True,acquisition=2,reset_on_end=True),
           'no_ground_splash':{'ground_splash':False},'ling_snapshot':{'ling_on_impact':False},
           'nominal':{'policy':'nominal','initial':0},'spawn_unit':{'policy':'unit','initial':0},
           'start_minus1':{'initial':4},'start_plus1':{'initial':6},
           'center_launch':{'volley_offset':0},'small_splash':{'splash':1.0}}
    runs={name:compare(opts) for name,opts in cases.items()}
    summary={k:r[0] for k,r in runs.items()}
    print(json.dumps(summary,ensure_ascii=False,indent=1))
    if len(sys.argv)>1:
        dest=Path(sys.argv[1])
        dest.mkdir(exist_ok=True,parents=True)
        (dest/'CE6-S1-metrics.json').write_text(json.dumps(summary,ensure_ascii=False,indent=1),'utf8')
        with (dest/'CE6-S1-comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f)
            w.writerow(['録画フレーム','実測F','撃破表示','旧予測F','旧誤差F','新予測F','新誤差F'])
            for a,b in zip(runs['v5'][1],runs['S1'][1],strict=True):
                w.writerow([*a,*b[3:]])

