"""Lower lane: HP width and position, stun VFX. No simulator imports."""
from pathlib import Path
import sys,csv
import cv2 as cv
import numpy as np

CLOCKS=[(2,480),(1,891),(2,341),(2,-2424)]
def measure(path,clip):
    step,origin=CLOCKS[clip-1]
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError(path)
        start=origin+step*4330
        v.set(1,start)
        for i in range(start,origin+step*4910):
            ok,m=v.read()
            if not ok:raise EOFError(i)
            b,g,r=m[856:860,1100:1560].astype(np.int16).transpose(2,0,1)
            red=(((r>142)&(r>g+65)&(r>b+75)&(g>52)).sum(axis=0)>=3)
            col=np.flatnonzero(red)
            def width(y,x):
                b,g,r=m[y-2:y+2,x:x+134].astype(np.int16).transpose(2,0,1)
                return int((((b>r+40)&(b>153)&(g>r+22)).sum(axis=0)>=3).sum())
            patch=m[620:677,1180:1290]
            white=patch.min(axis=2)
            yield [clip,i,(i-origin)/step,1100+int(col[0]) if len(col) else None,len(col),
                   width(858,1166),width(854,985),*[int((white>=q).sum()) for q in (185,210,235)]]
    finally:v.release()
if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    with (out/'bars.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['clip','image','frame','left','red','summon','ling','white185','white210','white235'])
        for clip,path in enumerate(sys.argv[2:],1):
            w.writerows(measure(path,clip))
            f.flush()

