import sys,csv
from pathlib import Path
import cv2 as cv
import numpy as np
from upper_edges import CLOCKS

def extract(clip,path):
    v=cv.VideoCapture(str(path))
    try:
        _,_,scale,offset=CLOCKS[clip][0]
        v.set(1,offset+205*scale)
        for i in range(offset+205*scale,offset+710*scale):
            ok,m=v.read()
            if not ok:raise EOFError(i)
            t=(i-offset)/scale
            lane=2 if t<450 else 1
            y=546 if lane==2 else 416
            b,g,r=m[y-116:y-48,1000:1070].astype(np.int16).transpose(2,0,1)
            white=int(((b>218)&(g>218)&(r>218)).sum())
            red=int(((r>b+50)&(r>g+30)&(r>132)).sum())
            yield [clip,lane,i,t,white,red,round(float((r-b).mean()),2)]
    finally:v.release()
if __name__=='__main__':
    with (Path(sys.argv[1])/'spark.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['clip','lane','image','frame','white','red','contrast'])
        for clip,path in enumerate(sys.argv[2:],1):w.writerows(extract(clip,path))

