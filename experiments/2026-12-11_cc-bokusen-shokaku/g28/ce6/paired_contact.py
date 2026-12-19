"""Same-lane hound stops, comparing two distinct arrival phases."""
import csv,json,sys
from pathlib import Path
from statistics import median
import cv2 as cv
import numpy as np
from combat import CE
from contact_poll import edges
from indicator_audit import POLL,score
from tie_audit import OBS
from audit import compare
from event_audit import samples,summary
from holdout import predict

WINDOWS=(1830,3528)
SPLIT=dict(POLL,policy='split_preview',horn_birth=(3,1))
CASES={'v8':{},'poll':POLL,'preview':SPLIT,
       'contact':dict(SPLIT,volley_offset=1.1),
       'double_info':dict(SPLIT,policy='double_info',volley_offset=1.1)}

def measure(path,scale,origin):
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError(path)
        for start in WINDOWS:
            v.set(1,origin+scale*start)
            rows=[]
            for i in range(28*scale):
                ok,m=v.read()
                if not ok:raise EOFError(path)
                b,g,r=m[545:548,970:1110].astype(np.int16).transpose(2,0,1)
                hp=int(np.median(((b>r+40)&(b>153)&(g>r+22)).sum(axis=1)))
                rows.append((start+i/scale,edges(m)[1],hp))
            size=scale*6
            j=next(i for i,(_,x,_) in enumerate(rows[:-size]) if 1070<x<1120 and
                   all(abs(y-x)<=1 for _,y,_ in rows[i:i+size]))
            k=next(i for i in range(max(j+1,3),len(rows)-2)
                   if max(r[2] for r in rows[i:i+3])<min(r[2] for r in rows[i-3:i]))
            yield dict(start=start,stop=rows[j][0],x=median(r[1] for r in rows[j:j+size]),
                       hurt=rows[k][0],before=rows[k-1][2],after=rows[k][2])
    finally:v.release()

def replay(opts,refs):
    log=CE(**opts).run_frames()['log']
    pair={}
    for start in WINDOWS:
        b,=[e for e in log if e['event']=='block' and e['name']=='soul1@(4, 2)'
            and start<=e['frame']<start+28]
        hit=next(e for e in log if e['event']=='damage' and e['target']==b['name']
                 and e['source']==b['id'])
        pair[start]=dict(stop=b['frame'],x=round(b['pos'][0],6),hurt=hit['frame'])
    errors={key:score([pair[r['start']][key]-r[key] for r in refs]) for key in ('stop','hurt')}
    lanes=[e['pos'][1] for e in log if e['event']=='launch' and e['name']=='horn']
    r,_=compare(opts)
    def outcome(r):return [r[k] for k in ('kills','leaks','frame')]
    return dict(opts=opts,pair=pair,errors=errors,events=summary(list(samples(**opts))),
        hud=r['displayed_within1'],outcome=outcome(r),
        lane_mismatches=[i for i,y in OBS.items() if lanes[i-1]!=y],
        takeover=[outcome(predict(skip,**opts)) for skip in (1,3)])

def run(folder,paths):
    folder.mkdir(exist_ok=True,parents=True)
    refs=[dict(video=p.name,**r) for p,(s,o) in zip(paths,[(2,480),(1,891),(2,343)],strict=True)
          for r in measure(p,s,o)]
    with (folder/'paired.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(refs[0]))
        w.writeheader()
        w.writerows(refs)
    results={k:replay(opts,refs) for k,opts in CASES.items()}
    (folder/'paired.json').write_text(json.dumps(results,indent=2),'utf8')
    for k,r in results.items():
        print(k,r['errors']['hurt']['within1'],r['hud'],r['lane_mismatches'],
              [v['within1'] for v in r['events'].values()],r['outcome'],r['takeover'])

if __name__=='__main__':run(Path(sys.argv[1]),list(map(Path,sys.argv[2:])))

