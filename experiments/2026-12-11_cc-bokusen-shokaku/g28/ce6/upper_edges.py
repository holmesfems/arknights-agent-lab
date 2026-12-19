"""CE-6 two upper lanes. Measure long continuous windows, independent of simulation."""
import sys,csv
from pathlib import Path
import cv2 as cv
import numpy as np
from contact_poll import edges
CLOCKS={1:[(100,4550,2,480)],2:[(100,4550,1,891)],
        3:[(100,780,1,1128),(795,4550,2,341)],
        4:[(100,3320,1,917),(3340,4550,2,-2424)]}
def scan(clip,path):
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError(path)
        for lo,hi,step,origin in CLOCKS[clip]:
            v.set(1,lo*step+origin)
            for i in range(lo*step+origin,hi*step+origin):
                ok,m=v.read()
                if not ok:raise EOFError(i)
                for lane,(y,x) in enumerate(zip([416,546],edges(m)),1):
                    b,g,r=m[y-2:y+2,964:1112].astype(np.int16).transpose(2,0,1)
                    base=(b>153)&(g>r+22)
                    counts=[]
                    for level in (40,60,80):
                        mask=base&(b>r+level)
                        counts.extend([int((mask.sum(axis=0)>=3).sum()),int(np.median(mask.sum(axis=1)))])
                    yield [clip,lane,i,(i-origin)/step,x,*counts]
    finally:v.release()

if __name__=='__main__':
    root=Path(sys.argv[1])
    root.mkdir(exist_ok=True,parents=True)
    clip=int(sys.argv[2])
    with (root/f'raw{clip}.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['clip','lane','image','frame','enemy_x','a40','m40','a60','m60','a80','m80'])
        w.writerows(scan(clip,sys.argv[3]))

