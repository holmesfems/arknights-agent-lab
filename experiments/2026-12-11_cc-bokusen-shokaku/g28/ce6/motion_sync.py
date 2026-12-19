"""Relative alignment of two 1x recordings using outside-lane motion only."""
import csv,sys
from pathlib import Path
from statistics import median
import cv2 as cv
import numpy as np

def read(v,i,length):
 v.set(1,i)
 images=[]
 for k in range(length):
  ok,m=v.read()
  if not ok:raise EOFError(i+k)
  images.append(cv.resize(cv.cvtColor(m[176:852,1410:1650],cv.COLOR_BGR2GRAY),(60,169),interpolation=cv.INTER_AREA))
 return np.array(images,dtype=np.float32)
def sync(video1,video3):
 a,b=map(lambda p:cv.VideoCapture(str(p)),(video1,video3))
 try:
  for t in (1200,1390,1570,1750,2030,2570,3260,3470,4240,4850):
   x=read(a,480+2*t,60)
   y=read(b,343+2*t-5,70)
   raw=[float(np.mean(np.abs(x-y[i:i+60]))) for i in range(11)]
   x=x[4:]-x[:-4]
   y=y[4:]-y[:-4]
   cost=[min(float(np.mean(np.abs(x[:,2:-2,2:-2]-y[i:i+56,2+dy:167+dy,2+dx:58+dx]))) for dy in (-1,0,1) for dx in (-1,0,1)) for i in range(11)]
   yield [t,int(np.argmin(raw))-5,int(np.argmin(cost))-5,*cost]
 finally:a.release();b.release()
def calibrate(path1,path3,out):
    records=list(sync(path1,path3))
    shift=median(r[2] for r in records)
    with (out/'alignment.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        csv.writer(fp).writerows([['start_F','raw_shift','motion_shift',*range(-5,6)],*records])
    if abs(shift)>=5:raise ValueError('minimum at window boundary')
    return shift

if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True,parents=True)
    print(calibrate(sys.argv[2],sys.argv[3],folder))

