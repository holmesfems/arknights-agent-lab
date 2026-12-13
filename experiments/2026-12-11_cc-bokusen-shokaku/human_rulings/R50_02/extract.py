"""Unaltered frames plus upper-row crops. Run from experiment folder."""
from pathlib import Path
import sys, cv2, numpy as np
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parents[1]))
from g25_run50.rebuild import VIDEO
import gauge
cap=cv2.VideoCapture(str(VIDEO))
cap.set(1,1749)
ims=[]
for i in range(1749,1803):
    ok,v=cap.read()
    assert ok
    assert cv2.imwrite(str(d/f'f{i}.png'),v)
    if i not in (1784,1785,1788,1794,1797,1801): continue
    t=gauge.read_fill(v[:,:,::-1],7)
    if i>=1797:t=300+(300-t)/19
    crop=cv2.resize(v[37:140,404:548],None,fx=3,fy=3,interpolation=cv2.INTER_LINEAR)
    pane=cv2.copyMakeBorder(crop,40,5,4,4,cv2.BORDER_CONSTANT,value=(36,26,20))
    cv2.putText(pane,f'f{i}     ~{t:.1f}s     (6,0)',(15,28),0,.72,(255,255,255),1,cv2.LINE_AA)
    ims.append(pane)
cap.release()
cv2.imwrite(str(d/'sequence.png'),np.vstack((np.hstack(ims[:3]),np.hstack(ims[3:]))))

