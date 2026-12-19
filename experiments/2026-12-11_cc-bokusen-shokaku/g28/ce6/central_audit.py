"""Input uncertainty and failed-lock tests. Never load annotations into combat."""
from pathlib import Path
import sys,json,csv
from motion_sync import calibrate
import cv2 as cv
import numpy as np
from scan_audit import SCAN
from combat import CE
from holdout import prefix
from indicator_audit import score
from summon_audit import WINDOWS,samples
from audit import observations

ORIGINS=(506,891,1128,917)

def deployment(video,origin):
    video.set(1,origin+12)
    changes=[]
    prev=None
    for f in range(12,31):
        ok,m=video.read()
        if not ok:raise EOFError(f)
        digits=m[742:805,1798:1918,1]>165
        lane=m[280:560,950:1130]
        if prev is not None and np.count_nonzero(digits!=prev)>200 and cv.absdiff(lane,old).mean()>5:
            changes.append(f)
        prev,old=digits,lane
    f,=changes
    return f

def measure(paths):
    placements=[]
    refs=[]
    for vid,(path,origin) in enumerate(zip(paths,ORIGINS,strict=True),1):
        v=cv.VideoCapture(str(path))
        try:
            if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError(path)
            placements.append(deployment(v,origin))
            for group,(lane,start,end,first,second) in enumerate(WINDOWS):
                # The two takeover clips are scored only in the first two
                # encounters where the speed and time origin are known here.
                if vid>=3 and start>=2000:continue
                s,o={1:(2,480),2:(1,891),3:(1,1128) if start<750 else (2,343),4:(1,917)}[vid]
                top=275 if lane==1 else 415
                v.set(1,start*s+o)
                edges=[]
                prev=None
                for j in range((end-start)*s):
                    ok,m=v.read()
                    if not ok:raise EOFError(j)
                    n=cv.countNonZero(cv.compare(cv.cvtColor(m[top:top+120,1080:1310],
                                                              cv.COLOR_BGR2GRAY),241,cv.CMP_GE))
                    if prev is not None and prev<400<=n:edges.append(start+j/s)
                    prev=n
                # Transfer labels across repeats using only the original video,
                # excluding the bright overlapping artillery blasts.
                for k,f in enumerate(first):
                    t,=[x for x in edges if abs(x-f)<=4]
                    if vid<=2 and t!=(first if vid==1 else second)[k]:raise ValueError((vid,t))
                    refs.append((vid,group,k,lane,int(t*s+o),t))
        finally:v.release()
    return placements,refs

def run_chart(options,placement=None,skip=0):
    b,_=prefix(skip,**options)
    if placement is not None:
        # Sensitivity test on the observed user input. Preserve the plan on disk.
        f,action=min(((f,a) for f,actions in b.actions.items() for a in actions
                      if a[0]=='deploy' and a[1]['key']=='soul1'),key=lambda x:x[0])
        b.actions[f].remove(action)
        b.actions.setdefault(placement,[]).append(action)
    return b.run_frames()

def evaluate(opts,placement,refs,shift):
    r=run_chart(opts,placement)
    log=r['log']
    if any(e['event']=='invalid' for e in log):raise ValueError('invalid input')
    predictions=iter(samples(log))
    times={(j,i):next(predictions)[4] for j,(_,_,_,ts,_) in enumerate(WINDOWS)
           for i in range(len(ts))}
    if next(predictions,None) is not None:raise ValueError('extra launch')
    rows=[(*x,times[x[1],x[2]],times[x[1],x[2]]-x[-1]) for x in refs]
    kills=[e['frame'] for e in log if e['event']=='kill']
    visible={i+1 for i,t in enumerate(kills) if i+1==len(kills) or kills[i+1]!=t}
    aligned=[x[-1]+(shift/2 if x[1]>=2 else 0) for x in rows if x[0]==3]
    result=dict(placement=placement,options=opts,aligned_third=score(aligned),
                flashes=[score([x[-1] for x in rows if x[0]==i])
                for i in range(1,5)],hud=sum(n in visible and abs(kills[n-1]-f)<=1
                for _,f,n in observations()))
    def outcome(x):return [x[k] for k in ('kills','leaks','frame')]
    result['outcomes']=[outcome(r)]+[outcome(run_chart(opts,placement,s)) for s in (1,3)]
    return result,rows

def third_signals(out,edges,placement,shift):
    from pre_takeover import score as score_signals
    log=run_chart(dict(SCAN,reset_idle_scan=True),placement,1)['log']
    rows=score_signals(edges,out,log=log,relative_shift=shift)
    return {key:{name:score([row[col] for row in rows if row[1]==key])
                 for name,col in [('raw',5),('aligned',7)]} for key in sorted({row[1] for row in rows})}

def run(out,paths,edges_path=None):
    out.mkdir(exist_ok=True,parents=True)
    shift=calibrate(paths[0],paths[2],out)
    positions,refs=measure(paths)
    print('observed placement',positions)
    results={'observed':positions,'third_shift_images':shift}
    rows=[]
    for label,opts,choices in [('v8',{},[None]),('scan',SCAN,[None]),
            ('retry',dict(SCAN,reset_idle_scan=True),[None,*range(min(positions),max(positions)+1)])]:
        for choice in choices:
            name=label if choice is None else label+'_'+str(choice)
            r,details=evaluate(opts,choice,refs,shift)
            print(name,[x['within1'] for x in r['flashes']],r['aligned_third']['within1'],r['hud'],r['outcomes'])
            results[name]=r
            rows.extend([[name,*x] for x in details])
    if edges_path is not None:
        edges=json.loads(edges_path.read_text('utf-8-sig'))
        results['third_signals']=third_signals(out,edges,round(sum(positions)/len(positions)),shift)
    (out/'metrics.json').write_text(json.dumps(results,indent=2),'utf8')
    with (out/'flashes.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows([['setting','video','window','ordinal','lane','image','observed','predicted','error'],*rows])
if __name__=='__main__':
    if len(sys.argv) not in (6,7):raise SystemExit('out video1 video2 video3 video4 [edges.json]')
    run(Path(sys.argv[1]),list(map(Path,sys.argv[2:6])),Path(sys.argv[6]) if len(sys.argv)==7 else None)

