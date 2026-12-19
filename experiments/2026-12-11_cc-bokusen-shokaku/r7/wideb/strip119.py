"""Inspect the top lane and HUD against the local recording clock (seconds)."""
from pathlib import Path
import sys,csv,cv2,numpy as np
from bisect import bisect_left
p=Path('../../tmp/cc/film')/('G3A'+sys.argv[1])
with (p/'battle.frames.csv').open() as f:times=[float(x['elapsed_sec']) for x in csv.DictReader(f)]
v=cv2.VideoCapture(str(p/'battle.mp4'))
n=int(sys.argv[4]); step=float(sys.argv[3])
t=float(sys.argv[2])
out=[]
i=bisect_left(times,t)
v.set(1,i)
for j in range(n):
    k=bisect_left(times,t+j*step)
    while i<k:v.grab();i+=1
    ok,f=v.read();i+=1
    if not ok:break
    im=cv2.resize(f[:420,405:1155],(450,252))
    cv2.putText(im,str(round(times[k],2)),(3,239),0,.55,(0,255,255),2)
    out.append(im)
v.release()
cv2.imwrite(str(p/'upper119.jpg'),np.vstack([np.hstack(out[i:i+3]) for i in range(0,len(out)-2,3)]))
