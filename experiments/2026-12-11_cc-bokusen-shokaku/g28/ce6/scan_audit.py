"""World scan and idle contact ablation. Video pixels are observations only."""
import sys,csv,json
from pathlib import Path
import cv2 as cv
import numpy as np
from audit import compare
from event_audit import samples,summary
from holdout import prefix
from paired_contact import CASES
from indicator_audit import score
from keep_audit import MARKS
from repeat import COUNTERS
from tie_audit import OBS
import summon_audit

BASE=dict(CASES['contact'],ties='midpoint')
SCAN=dict(BASE,idle_contact=True,shared_scan=True)
CASES_SCAN={'v8':{},'midpoint':BASE,'idle':dict(BASE,idle_contact=True),
            'shared':dict(BASE,shared_scan=True),'both':SCAN}
CLOCKS=[(2,480),(1,891),(2,343),(2,-2422)]
UNIT='soul1@(6, 1)'

def frames(path,start,count):
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError(path)
        v.set(1,start)
        for i in range(count):
            ok,m=v.read()
            if not ok:raise EOFError(start+i)
            yield m
    finally:v.release()

def gray(m):return cv.cvtColor(m,cv.COLOR_BGR2GRAY)

def measure(paths):
    # Same helmet in an unobstructed earlier encounter, retained only in memory.
    ref,=frames(paths[0],2*838+480,1)
    template=gray(ref[219:247,1096:1126])
    for vid,((scale,origin),path) in enumerate(zip(CLOCKS,paths,strict=True),1):
        windows=[(4869,scale,origin)]
        if vid==4:windows.append((5231,2,-1921))
        for seq,(start,s,o) in enumerate(windows,1):
            track=[]
            for j,m in enumerate(frames(path,start*s+o,18*s)):
                region=gray(m[205:261,1380:1488])
                _,q,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(region,template,cv.TM_CCOEFF_NORMED))
                track.append((start+j/s,x,q))
            [(f,x,q)]=[track[i] for i in range(3*s,len(track)-1)
                        if track[i-3*s][1]>track[i-1][1] and
                        track[i][1]-track[i-1][1]>=8 and track[i+1][1]>=track[i][1]-1
                        and min(track[i][2],track[i-1][2])>.55]
            yield [vid,seq,'pose',1,f,round(f*s+o),round(q,3)]
            if seq==2:
                hp=[]
                for m in frames(path,5258*s+o,250*s):
                    b,g,r=m[411:414,1280:1415].astype(np.int16).transpose(2,0,1)
                    hp.append(int(np.median(((b>r+40)&(b>153)&(g>r+22)).sum(axis=1))))
                hits=[j for j in range(2,len(hp)-2) if hp[j-1]-hp[j]>10
                      and min(hp[j-2:j])-max(hp[j:j+3])>10]
                if len(hits)!=4:raise ValueError(hits)
                for n,j in enumerate(hits,1):yield [vid,seq,'hp',n,5258+j/s,5258*s+o+j,hp[j]]

def evaluate(opts,refs,repeat):
    runs={i:prefix(i,**opts)[0].run_frames() for i in (0,1,3)}
    log=runs[0]['log']
    hud,updates=compare(opts)
    if [x[2] for x in updates]!=COUNTERS or hud['missing_updates']:raise ValueError(hud)
    report=dict(options=opts,hud=hud['displayed_within1'],
                repeat=score([p[3]-f for p,f in zip(updates,repeat,strict=True)]),
                events=summary(list(samples(**opts))),
                summon=[summary(list(summon_audit.samples(log,i)))['summon_flash'] for i in (False,True)],
                results={k:[r[t] for t in ('kills','leaks','frame')] for k,r in runs.items()})
    lanes=[e['pos'][1] for e in log if e['event']=='launch' and e['name']=='horn']
    report['incorrect_lanes']=[n for n,lane in OBS.items() if lanes[n-1]!=lane]
    rows=[]
    for vid,skip in enumerate([0,0,1,3],1):
        events=runs[skip]['log']
        blocks=[e for e in events if e['event']=='block' and e['name']==UNIT]
        flashes=[e['frame'] for e in events if e['event']=='launch' and e['name']==UNIT]
        for i,j,k,n,f,_,_ in refs:
            if i!=vid:continue
            block=blocks[j-1]
            if k=='pose':p=block['frame']
            else:
                p=[e['frame'] for e in events if e['event']=='damage' and
                   e['target']==UNIT and e['source']==block['id']][n-1]
            rows.append([vid,j,k,n,f,p,p-f])
        for j,marks in enumerate(MARKS[vid-1],1):
            onsets=flashes[(2 if vid==4 else 1):9] if j==1 else flashes[9:18]
            for n,(f,p) in enumerate(zip(marks,onsets,strict=True),1):
                rows.append([vid,j,'flash',n,f,p,p-f])
    for k in ('pose','hp','flash'):report[k]=score([r[-1] for r in rows if r[2]==k])
    return report,rows

def run(out,repeatfile,paths):
    out.mkdir(parents=True,exist_ok=True)
    refs=list(measure(paths))
    repeat=json.loads(repeatfile.read_text('utf-8-sig'))['observations']['kill']
    reports={}
    details=[]
    for label,opts in CASES_SCAN.items():
        r,rows=evaluate(opts,refs,repeat)
        reports[label]=r
        details.extend([[label,*row] for row in rows])
        print(label,r['hud'],r['repeat']['within1'],[r[k]['within1'] for k in ('pose','hp','flash')],
              [x['within1'] for x in r['events'].values()],r['results'])
    (out/'metrics.json').write_text(json.dumps(reports,indent=2),'utf8')
    for name,header,data in [('observed','video sequence signal ordinal observed_F image score_or_width',refs),
          ('details','model video sequence signal ordinal observed_F predicted_F error_F',details)]:
        with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f).writerows([header.split(),*data])

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),list(map(Path,sys.argv[3:])))

