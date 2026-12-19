"""Compare spawn policies against silhouettes, HP bars and HUD transitions."""
import csv,json,sys
from pathlib import Path
from statistics import median
import audit,compare_spawn,event_audit,holdout
from combat import CE

POLL=dict(block_poll=True,poll_window=True,contact_wait=True,defer_block_target=True)
CASES={'v8':{},'poll':POLL,'indicators':dict(policy='indicators'),
       'both':dict(POLL,policy='indicators'),
       'visibility3':dict(POLL,policy='indicators',horn_birth=(3,1))}

def score(errors):
    return dict(n=len(errors),within1=sum(abs(e)<=1 for e in errors),
                median_abs=median(map(abs,errors)),max_abs=max(map(abs,errors)))

def run(folder,source):
    with source.open(encoding='utf-8-sig',newline='') as f:
        refs=list(csv.DictReader(f))
    folder.mkdir(parents=True,exist_ok=True)
    report={}
    details=[]
    for label,opts in CASES.items():
        b=CE(**opts)
        observations=list(compare_spawn.rows(b.data))
        spawns=sorted((f,e['index']) for f,a in b.actions.items() for k,e in a if k=='spawn')
        if sorted(j for f,j in spawns)!=list(range(len(observations))):raise ValueError(label)
        log=b.run_frames()['log']
        result,rows=audit.compare(opts)
        def add(metric,video,key,obs,pred):
            details.append([label,metric,video,key,obs,pred,pred-obs])
            return pred-obs
        spawn=[add('silhouette',1,j,observations[j]['observed'],f) for f,j in spawns]
        hud=[add('hud',1,n,f,p) for i,f,n,p,err in rows]
        bites=[]
        for video in range(1,5):
            for lane in (1,2):
                name=f'soul1@(4, {lane})'
                subset=[r for r in refs if int(r['video'])==video and int(r['lane'])==lane]
                hits=[e for e in log if e['event']=='damage' and e['target']==name
                      and 1645<=e['frame']<2000]
                if not subset:raise ValueError((video,lane))
                last=None
                for r,e in zip(subset,hits,strict=True):
                    hit=1 if last!=e['source'] else hit+1
                    last=e['source']
                    if int(r['hit'])!=hit:raise ValueError((video,r,e))
                    bites.append(add('hound',video,f"{lane}/{r['visible_stop']}/{hit}",
                                     float(r['hp_F']),e['frame']))
        def outcome(r):return [r[k] for k in ('kills','leaks','frame')]
        report[label]=dict(options=opts,silhouette=score(spawn),hound=score(bites),
            hud=score(hud),displayed=result['displayed_within1'],outcome=outcome(result),
            takeover={s:outcome(holdout.predict(s,**opts)) for s in (1,3)},
            events=event_audit.summary(list(event_audit.samples(**opts))))
        print(label,*[report[label][k]['within1'] for k in ('silhouette','hound','hud')],
              report[label]['takeover'])
    (folder/'metrics.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    with (folder/'errors.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows([['model','metric','video','key','observed','predicted','error'],*details])

if __name__=='__main__':run(*map(Path,sys.argv[1:]))

