"""Independent CE-6 ally HP edges. Run with output directory and three recordings."""
import csv,sys
from statistics import median
from math import ceil
import cv2 as cv
import numpy as np
from pathlib import Path

CLOCKS=[(2,480),(1,891),(2,343)]
# Video windows selected between deployments. Motion samples use the same
# clock as the preceding HUD studies. All windows precede takeover.
BANDS=[(830,930),(2200,2350),(2750,2900),(4400,4510)]
UPPER=[('soul1@(4, 1)',416,970),('soul1@(4, 2)',546,974)]
LOWER=[('soul1@(5, 4)',858,1166),('ling',854,985)]

def scan(path,idx):
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4))!=(1920,1080) or abs(v.get(5)-60)>.01:
            raise ValueError('expected 1080p60')
        scale,offset=CLOCKS[idx]
        for start,stop in BANDS+[(4400,4670),(4800,4850)]:
            upper=(start,stop) in BANDS
            regions=UPPER if upper else LOWER
            v.set(1,start*scale+offset)
            prev={}
            for i in range(start*scale+offset,stop*scale+offset):
                ok,m=v.read()
                if not ok:raise EOFError(i)
                for name,y,x in regions:
                    b,g,r=m[y-2:y+2,x:x+134].astype(np.int16).transpose(2,0,1)
                    value=int((((b>r+40)&(b>153)&(g>r+22)).sum(axis=0)>=3).sum())
                    if prev.get(name,value)-value>=(5 if upper else 12):
                        yield (name,i,(i-offset)/scale,prev[name],value)
                    prev[name]=value
    finally:v.release()

def model(**options):
    from combat import CE
    block={}
    attack={}
    result={name:[] for name,y,x in UPPER+LOWER}
    for e in CE(**options).run_frames()['log']:
        t=e['frame']
        if e['event']=='block':block[e['id']]=t
        if e['event']=='attack' and isinstance(e['source'],int):attack[e['source']]=e
        if e['event']!='damage' or e['target'] not in result:continue
        name=e['target']
        if name in [r[0] for r in UPPER]:
            if not any(a<=t<b for a,b in BANDS):continue
        elif not 4400<=t<4850:continue
        a=attack[e['source']]
        result[name].append((block[e['source']],a['start'],t,a['clip']))
    return result

def compare(paths,folder):
    modes={'standard':{},'poll':dict(block_poll=True),
           'window':dict(block_poll=True,poll_window=True),
           'window_wait':dict(block_poll=True,poll_window=True,contact_wait=True),
           'poll_no_wait':dict(block_poll=True,stance_wait=0),
           'poll_extra_wait':dict(block_poll=True,stance_wait=2)}
    models={k:model(**v) for k,v in modes.items()}
    rows=[]
    for idx,path in enumerate(paths):
        marks=list(scan(path,idx))
        for mode,pred in models.items():
            for name,hits in pred.items():
                actual=[m for m in marks if m[0]==name]
                if len(hits)!=len(actual):raise ValueError((path,mode,name,len(hits),actual))
                for (_,i,f,px,after),(b,s,t,clip) in zip(actual,hits,strict=True):
                    group='upper' if name in [r[0] for r in UPPER] else 'lower'
                    rows.append((idx+1,mode,group,name,i,f,px,after,b,s,clip,t,t-f))
    folder.mkdir(exist_ok=True,parents=True)
    with (folder/'hp_events.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        csv.writer(fp).writerows([['recording','mode','group','recipient','video','observed_F',
             'before_px','after_px','block_F','attack_F','clip','damage_F','error_F'],*rows])
    with (folder/'hp_metrics.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        w=csv.writer(fp)
        w.writerow(['recording','mode','group','within1','total','median_abs','p90_abs','max_abs'])
        for idx in (1,2,3,'all'):
            for key in modes:
                for group in ('upper','lower','both'):
                    d=sorted(abs(r[-1]) for r in rows if r[1]==key and idx in ('all',r[0]) and group in ('both',r[2]))
                    row=[idx,key,group,sum(x<=1 for x in d),len(d),median(d),d[ceil(.9*len(d))-1],max(d)]
                    w.writerow(row)
                    if idx=='all' or group=='both':print(*row)

if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('hp_audit.py OUT FIRST REPEAT TAKEOVER')
    compare(sys.argv[2:],Path(sys.argv[1]))

