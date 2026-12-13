"""Replay manually labelled glyph transitions on the uncut 60 fps trial."""
from pathlib import Path
import cv2 as cv
import numpy as np
import sys,json
out=Path(__file__).parent
src=Path(sys.argv[1])
v=cv.VideoCapture(str(src))
assert v.isOpened() and (v.get(3),v.get(4),v.get(5))==(1920,1080,60)
labels=['E','D','C','B','A','A cleared']
marks=[[3264,3504,3744,3986,4226,4466],[5206,5446,5686,5928,6168,6408]]
centers=[(1026,545),(894,545),(896,435),(771,435),(776,333),(776,333)]
width=[]
frames={}
wanted={f+k for row in marks for f in row for k in [-1,0]}
start=min(wanted)
v.set(1,start)
for i in range(start,max(wanted)+1):
    ok,im=v.read()
    assert ok
    width.append(np.median((im[811:816,1738:1920].min(2)>155).sum(1)))
    if i in wanted:frames[i]=im[260:620,700:1100].copy()
v.release()
phase=np.rint(np.array(width)/6.25).astype(int)
clock=phase+30*np.cumsum(np.r_[False,np.diff(phase)<-15])
assert np.max(abs(np.diff(clock)))<=2
grid=[]
result=dict(recording=src.name,fps=60,frame_base=0,game_hz=30,fish=[])
for n,row in enumerate(marks,1):
    ticks=[int(clock[f-start]-clock[row[0]-start]) for f in row]
    result['fish'].append(dict(events=labels,video_frames=row,video_seconds=[round(f/60,4) for f in row],
        relative_ticks=ticks,intervals=np.diff(ticks).tolist()))
    cells=[]
    for label,(x,y),f,t in zip(labels,centers,row,ticks):
        strip=np.zeros((48,132,3),np.uint8)
        cv.putText(strip,f'{n}  {label}',(3,17),0,.49,(90,215,255),1,cv.LINE_AA)
        cv.putText(strip,f'v{f}  +{t}F',(3,38),0,.46,(250,250,250),1,cv.LINE_AA)
        cells.append(np.vstack([strip]+[frames[k][y-314:y-206,x-766:x-634] for k in (f-1,f)]))
    grid.append(np.hstack(cells))
cv.imwrite(str(out/'fish_trial1.jpg'),np.vstack(grid),[cv.IMWRITE_JPEG_QUALITY,95])
(out/'fish_trial1.json').write_text(json.dumps(result,indent=2),'utf8')
print(result)
