"""Independent 2x HUD audit. Run repeat.py <1080p60 MP4> <output directory>."""
import csv,sys,json
from pathlib import Path
from statistics import median
from math import ceil
import cv2 as cv
import numpy as np

# Video annotations, zero based. Values below reviewed from HUD crops.
ORIGIN=891
COUNTERS=[1,2,3,4,6,7,8,9,10,11,12,13,14,15,17,18,19,20,21,22,24,25,27,30,31,32,34,35,36,38,41]

def extract(path):
    v=cv.VideoCapture(str(path))
    if (v.get(3),v.get(4))!=(1920,1080) or abs(v.get(5)-60)>.01:raise ValueError('1080p60 required')
    previous={}
    events={k:[] for k in ('speed','kill','cost','hp','ammo')}
    try:
        for i in range(ORIGIN+5248):
            if not v.grab():raise EOFError(i)
            if i<ORIGIN-1:continue
            m=v.retrieve()[1]
            for key,roi,limit in [('speed',m[39:90,1600:1680,1],110),
                                  ('kill',m[22:68,800:910,1],45),
                                  ('cost',m[742:805,1798:1918,1],200)]:
                mask=roi>165
                if key in previous and np.count_nonzero(mask!=previous[key])>limit:
                    events[key].append(i-ORIGIN)
                previous[key]=mask
            if 5118<=i-ORIGIN and len(events['kill'])<len(COUNTERS):
                b,g,r=m[412,1283:1409].T.astype(int)
                hp=int(((b>r+40)&(b>153)&(g>r+22)).sum())
                if abs(hp-previous.get('hp',0))>12:events['hp'].append([i-ORIGIN,hp])
                previous['hp']=hp
                blue=int(m[548,656,0])>int(m[548,656,2])
                if blue and previous.get('blue')==False:events['ammo'].append(i-ORIGIN)
                previous['blue']=blue
    finally:v.release()
    if events['speed'][0]!=0 or len(events['kill'])!=len(COUNTERS):
        raise ValueError('Check recording, speed and HUD crops before matching')
    return events

def save(events,out):
    from audit import compare
    out.mkdir(exist_ok=True,parents=True)
    report={'video_origin':ORIGIN,'observations':events}
    rows=[]
    for name,opt in [('v3',dict(tracking=False)),('v4',dict(summon_scan=False,horn_cycle=False)),
                     ('v5',dict(horn_cycle=False)),('v6',{})]:
        _,pred=compare(opt)
        by_count={row[2]:row for row in pred}
        errors=[]
        for n,f in zip(COUNTERS,events['kill'],strict=True):
            row=by_count[n]
            error=row[3]-f
            rows.append([name,n,ORIGIN+f,f,row[1],row[3],error])
            errors.append(abs(error))
        report[name]=dict(within1=sum(e<=1 for e in errors),median=median(errors),
                          p90=sorted(errors)[ceil(.9*len(errors))-1],maximum=max(errors))
    with (out/'CE6-repeat.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['model','kills','video2','game2','game1','prediction','error2'])
        w.writerows(rows)
    (out/'CE6-repeat.json').write_text(json.dumps(report,indent=1),'utf8')
    print(report['v5'],report['v6'],events['hp'],events['ammo'])

if __name__=='__main__':save(extract(sys.argv[1]),Path(sys.argv[2]))

