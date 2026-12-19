"""Frozen 3-operation omission and Ling S1 attack interval audit."""
from pathlib import Path
import sys,json,csv
import cv2 as cv
import numpy as np
def scan(path,start,end):
    v=cv.VideoCapture(str(path))
    v.set(1,start)
    prev={}
    signals={k:[] for k in ('dp','hud','life','hp','ammo')}
    try:
        for i in range(start,end):
            ok,m=v.read()
            if not ok:raise EOFError(i)
            for k,roi,d in [('dp',m[742:805,1798:1918,1],200),
                            ('hud',m[22:68,800:910,1],45),('life',m[20:69,1115:1175,2],120)]:
                mask=roi>165
                if k in prev and np.count_nonzero(mask!=prev[k])>d:signals[k].append(i)
                prev[k]=mask
            for k,y,x in [('hp',412,1283),('ammo',549,656)]:
                b,g,r=m[y,x:x+126].T.astype(int)
                mask=(b>r+40)&(b>153)&(g>r+22) if k=='hp' else (r>140)&(r>g*1.2)&(r>b*2)
                n=int(mask.sum())
                if abs(n-prev.get(k,n))>=7:signals[k].append([i,n])
                prev[k]=n
    finally:v.release()
    return signals

def verify(paths):
    for path,clock,marks in zip(paths,CLOCKS,MARKS,strict=True):
        step,origin=clock
        v=cv.VideoCapture(str(path))
        try:
            if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError('1080p60 required')
            for group in marks:
                indices={round(origin+step*f) for f in group}
                start=min(indices)-1
                v.set(1,start)
                prev=None
                for i in range(start,max(indices)+1):
                    ok,m=v.read()
                    if not ok:raise EOFError(i)
                    n=np.count_nonzero(cv.cvtColor(m[254:396,1360:1560],cv.COLOR_BGR2GRAY)>=241)
                    if i in indices and not prev<400<=n:raise ValueError((i,prev,n))
                    prev=n
        finally:v.release()

# Reviewed right-lane S1 light onsets, excluding overlaps with the first
# blast and enemy attacks. Frames based on each recording's existing clock.
CLOCKS=[(2,480),(1,891),(2,343),(2,-1921)]
MARKS=[
 [[4914.5,4939.5,4964.5,4989.5,5015,5039.5,5064.5]],
 [[4915,4940,4965,4990,5015,5040,5065]],
 [[4914,4939,4964,4989,5014,5039,5064]],
 [[4938.5,4963.5,4988.5,5013.5,5038.5,5063.5,5088.5],
  [5253,5278,5303,5327,5353,5378,5403,5428,5453]]]

def audit(folder,paths):
    from holdout import prefix,predict
    frozen=json.loads((folder/'before.json').read_text('utf8'))
    for key,opts in [('standard',{}),('window_wait',dict(block_poll=True,poll_window=True,contact_wait=True))]:
        if frozen[key]!=json.loads(json.dumps(predict(3,summon_compression=False,**opts))):
            raise ValueError('forecast changed')
    verify(paths)
    edges=scan(paths[-1],7920,10140)
    if edges['dp']!=list(range(7979,10140,180)):raise ValueError(edges)
    if edges['life']!=edges['hud'][-1:]:raise ValueError('resolved count includes leak')
    rows=[]
    for idx,marks in enumerate(MARKS):
        start=2 if idx==3 else 1
        predictions=[]
        for setting in (False,True):
            log=prefix(3 if idx==3 else 0,summon_compression=setting)[0].run_frames()['log']
            events=[e['frame'] for e in log if e['event']=='launch' and e['name']=='soul1@(6, 1)']
            predictions.append([events[start:9],events[9:18]])
        for j,group in enumerate(marks):
            for k,(f,old,new) in enumerate(zip(group,predictions[0][j],predictions[1][j],strict=True)):
                rows.append([idx+1,j+1,k+1,f,old,old-f,new,new-f])
    with (folder/'summon.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        csv.writer(fp).writerows([['video','sequence','sample','observed_F','v7','error7','v8','error8'],*rows])
    for i in (1,2,3,4,'all'):
        rs=[x for x in rows if i in ('all',x[0])]
        print(i,len(rs),[(sum(abs(r[j])<=1 for r in rs),max(abs(r[j]) for r in rs)) for j in (5,7)])
    summary=[]
    def times(data):
        return [e['frame'] for e in data['events'] if e['event']=='kill' and e['count']!=38]+[data['frame']]
    for k,i,a,b,c in zip([36,37,39,40,'leak'],edges['hud'],times(frozen['standard']),
                           times(frozen['window_wait']),times(predict(3)),strict=True):
        f=(i+1921)/2
        summary.append([k,i,f,a,a-f,b,b-f,c,c-f])
    with (folder/'result.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        csv.writer(fp).writerows([['resolved','video_frame','observed_F','standard','error','window_wait','error_poll','v8','error8'],*summary])
    print(summary)
if __name__=='__main__':audit(Path(sys.argv[1]),sys.argv[2:])

