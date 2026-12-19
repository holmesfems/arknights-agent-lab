"""CE-6 contact polling experiment. Observations are not simulator inputs."""
from pathlib import Path
import csv,sys
from statistics import median
import cv2 as cv
import numpy as np
from combat import CE
from tie_audit import OBS
from audit import compare
from event_audit import samples,summary
from holdout import predict

def edges(m):
 result=[]
 for y in (416,547):
    b,g,r=m[y-1:y+3,1040:1320].astype(np.int16).transpose(2,0,1)
    mask=np.sum((r>b+65)&(r>135)&(g<155)&(g>b+8),axis=0)>=3
    runs=np.split(x:=np.flatnonzero(mask),np.flatnonzero(np.diff(x)>1)+1)
    candidates=[a for a in runs if len(a)>9]
    result.append(int(max(candidates,key=len)[0])+1040 if candidates else 0)
 return result

def positions(path):
    v=cv.VideoCapture(str(path))
    if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError('1080p60 required')
    try:
        # Left edge of enemy health at each reviewed launch. Sample a short
        # window to reject one-frame compression/FX; rows are measured separately.
        for n,i in zip(OBS,(2034,2183,4883,5053,5863,6033,7253,9293),strict=True):
            v.set(1,i-2)
            rows=[edges(v.read()[1]) for _ in range(5)]
            yield n,i,[median(x for x in xs if x) for xs in zip(*rows)]
    finally:v.release()

def score(path,out):
    out.mkdir(exist_ok=True,parents=True)
    marks=list(positions(path))
    rows=[]
    for block,rank in [(False,False),(False,True),(True,False),(True,True)]:
        opts=dict(block_poll=block,rank_poll=rank)
        log=CE(**opts).run_frames()['log']
        attacks=[e for e in log if e['event']=='attack' and e['source']=='horn']
        shots=[e for e in log if e['event']=='launch' and e['name']=='horn']
        hits=[e for e in log if e['event'] in ('impact','ground_impact') and e['name']=='horn']
        count=0
        for n,i,(top,bottom) in marks:
            launch=shots[n-1]
            locked=next(e for e in attacks if e['launch']==launch['frame'])
            y=int(launch['pos'][1])
            count+=int(OBS[n]==y)
            rows.append((int(block),int(rank),n,i,top,bottom,locked['frame'],OBS[n],y,
                hits[n-1]['frame']-launch['frame']))
        r,_=compare(opts)
        stats=summary(list(samples(**opts)))
        end=predict(1,**opts)
        damage=[e['frame'] for e in end['events'] if e['event']=='damage' and e['target']=='horn']
        print(block,rank,count,r['within1'],stats['horn_impact']['within1'],stats['ally_damage']['within1'],
              r['frame'],end['frame'],damage)
    with (out/'poll.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        csv.writer(fp).writerows([['block_poll','rank_poll','shot','video','upper_x_px','lower_x_px','start','observed_row','model_row','flight_F'],*rows])
if __name__=='__main__':score(sys.argv[1],Path(sys.argv[2]))

