from pathlib import Path
import cv2,sys,numpy as np
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parents[1]))
import gauge
v=cv2.VideoCapture('F:/home/videos/2026-12-11 19-09-12.mp4')
assert v.get(5)==60
v.set(1,17120)
rows=[]
for i in range(17120,17490):
 assert v.grab()
 if i not in (17140,17161,17176,17336,17344,17360,17436,17446,17462,17486):continue
 f=v.retrieve()[1]
 t=gauge.read_fill(f[:,:,::-1],5)
 print(i,round(t,2))
 cv2.imwrite(str(d/f'orig{i}.png'),f)
 if i in (17360,17486):cv2.imwrite(str(d/f'board{i}.png'),cv2.resize(f,(880,495),interpolation=cv2.INTER_AREA))
 if i==17486:break
 q=cv2.resize(f[86:555,917:1757],(456,255),interpolation=cv2.INTER_AREA)
 q=cv2.copyMakeBorder(q,34,3,3,3,cv2.BORDER_CONSTANT,value=(38,25,15))
 cv2.putText(q,f'f{i}    4:{i/60-240:05.2f}    ~{t:.1f}s',(11,23),0,.6,(255,255,255),1,cv2.LINE_AA)
 rows.append(q)
cv2.imwrite(str(d/'run50.png'),np.vstack([np.hstack(rows[i:i+3]) for i in (0,3,6)]))
v.release()
