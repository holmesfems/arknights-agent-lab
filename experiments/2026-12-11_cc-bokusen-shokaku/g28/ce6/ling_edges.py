"""Read Ling hit flashes, enemy health bars and staff from the original videos."""
import csv,sys
from pathlib import Path
import cv2 as cv
import numpy as np
from staff_audit import STAFF

def read(path,clip):
    # Transfer measurement windows from the first recording. No combat input.
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError(path)
        for n,t in enumerate([*STAFF[0],3764],1):
            step,origin={1:(2,480),2:(1,891),3:(2,343),4:((1,917) if t<3330 else (2,-2424) if t<4900 else (2,-1923))}[clip]
            # The final S1 bolt straddles the takeover in recording 3.
            if clip==3:origin=341
            if clip==3 and n==33:origin=638
            first=int((t-6)*step+origin)
            v.set(1,first)
            for i in range(first,int((t+18)*step+origin)):
                ok,m=v.read()
                if not ok:raise EOFError(i)
                row=[clip,n,i,(i-origin)/step,int((m[625:720,940:1015].min(axis=2)>215).sum())]
                for y in [693,858]:
                    b,g,r=m[y-2:y+2,1110:1680].astype(np.int16).transpose(2,0,1)
                    hp=np.count_nonzero(((r>142)&(r>g+65)&(r>b+75)&(g>52)).sum(axis=0)>=3)
                    patch=m[y-145:y-16,1120:1650]
                    light=np.count_nonzero(patch.min(axis=2)>220)
                    row.extend([hp,light])
                trail=m[660:735,1035:1085].min(axis=2)
                yield [*row,int((trail>202).sum()),int((trail>225).sum())]
    finally:v.release()

if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    with (out/'raw.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['clip','shot','image','frame','staff','hp3','flash3','hp4','flash4','trail','white'])
        for k,path in enumerate(sys.argv[2:],1):
            w.writerows(read(path,k))
            f.flush()

