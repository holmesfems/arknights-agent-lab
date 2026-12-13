from pathlib import Path
import cv2,sys,numpy as np
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parents[2]))
from g25_run50.rebuild import VIDEO
import gauge
cap=cv2.VideoCapture(str(VIDEO));cap.set(1,1080)
a=[]
for i in range(1080,1124):
    ok,v=cap.read()
    assert ok
    cv2.imwrite(str(d/f'f{i}.png'),v)
    if i not in [1087,1090,1092,1096,1101,1106]: continue
    t=gauge.read_fill(v[:,:,::-1],4)
    if 1088<=i<=1095:t=180+(180-t)/19
    if i>=1096:t+=40
    q=cv2.resize(v[35:142,335:555],None,fx=2,fy=2,interpolation=cv2.INTER_LINEAR)
    q=cv2.copyMakeBorder(q,38,4,4,4,cv2.BORDER_CONSTANT,value=(36,26,20))
    cv2.putText(q,f'f{i}    ~{t:.1f}s',(15,26),0,.65,(255,255,255),1,cv2.LINE_AA)
    cv2.putText(q,'(6,0)',(245,26),0,.55,(0,210,255),1,cv2.LINE_AA)
    a.append(q)
cap.release()
cv2.imwrite(str(d/'sequence.png'),np.vstack([np.hstack(a[:3]),np.hstack(a[3:])]))
