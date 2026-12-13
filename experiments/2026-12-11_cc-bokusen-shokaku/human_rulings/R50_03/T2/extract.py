import cv2,numpy as np,sys
from pathlib import Path
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parents[2]))
import gauge
c=cv2.VideoCapture('F:/home/videos/2026-12-13 15-07-36.mp4')
assert c.get(5)==60
for name,ts in [('spawn',[150,151.5,152.5,155]),('turn',[162.3,162.6,162.9,163.3]),('move',[166,168.5,172,173]),('end',[178,178.5,178.9,179.6])]:
 row=[]
 for t in ts:
    i=round(60*t)
    c.set(1,i)
    ok,f=c.read()
    assert ok
    cv2.imwrite(str(d/f'f{i}.png'),f)
    print(t,round(gauge.read_fill(f[:,:,::-1],1)-20,2))
    if name=='spawn':q=f[:880,700:1370]
    else:q=np.vstack([f[0:100,620:1320],f[330:680,620:1320]])
    q=cv2.resize(q,(326,round(326*q.shape[0]/q.shape[1])),interpolation=cv2.INTER_AREA)
    q=cv2.copyMakeBorder(q,31,3,2,2,cv2.BORDER_CONSTANT,value=(41,31,21))
    cv2.putText(q,f'02:{t-120:04.1f}    f{i}',(9,22),0,.57,(255,255,255),1,cv2.LINE_AA)
    row.append(q)
 cv2.imwrite(str(d/(name+'.png')),np.hstack(row))
c.release()
