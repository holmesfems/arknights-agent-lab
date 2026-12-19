"""Review of Run 50 using the existing 4fps clip. Frame indices start at zero."""
import cv2
import numpy as np
import sys
from rebuild import VIDEO,OUT,LAB
sys.path.insert(0,str(LAB))
import gauge


def sheet(name,indices,box,cols,zoom=1):
    x,y,w,h=box
    ims=[]
    for i in indices:
        g=frames[i][y:y+h,x:x+w].copy()
        cv2.putText(g,str(i),(0,18),0,.5,(0,255,0))
        ims.append(g)
    plate=np.vstack([np.hstack(ims[i:i+cols]) for i in range(0,len(ims),cols)])
    cv2.imwrite(str(OUT/name),cv2.resize(plate,None,fx=zoom,fy=zoom))


v=cv2.VideoCapture(str(VIDEO))
frames={}
for i in range(1876):
    ok,f=v.read()
    if not ok:
        raise ValueError(i)
    if 420<=i<=1290 or 1410<=i<1875:
        frames[i]=f
v.release()
sheet("fish_context.jpg",range(424,660,8),(320,0,370,200),5)
sheet("fish19.jpg",range(644,788,4),(381,0,310,188),6)
sheet("hoshi_profile.jpg",range(653,665,2),(0,0,225,450),6)
sheet("stop19.jpg",range(782,790),(0,124,300,132),2)
sheet("close19.jpg",[666,667,669,672,673,675,679,683],(438,35,259,120),2,2)
sheet("left19.jpg",[673,675,677,679,681,683,690,696,698,704,710,721],(377,35,193,110),3,2)
sheet("flyers.jpg",range(916,1012,4),(488,145,272,190),6)
sheet("flyers44.jpg",range(1170,1290,5),(488,145,272,190),6)
sheet("birth44.jpg",range(1146,1170),(510,141,210,168),6)
sheet("coins55.jpg",range(1412,1530,4),(419,46,301,148),6)
sheet("launch.jpg",[i for i in range(1472,1522) if not 1492<=i<1502],(414,42,303,154),5)
sheet("final_frogs.jpg",range(1515,1875,15),(297,22,394,128),4)
ims=[]
for i in range(1551,1610,3):
    f=frames[i]
    g=np.hstack([f[45:154,330:594],f[290:399,728:800]])
    cv2.putText(g,str(i),(0,18),0,.5,(0,255,0))
    ims.append(g)
cv2.imwrite(str(OUT/'courier.jpg'),np.vstack([np.hstack(ims[i:i+4]) for i in range(0,20,4)]))
for i in (980,1009,1030):
    cv2.imwrite(str(OUT/f"fr{i}.jpg"),frames[i])
t,roi=gauge.extract(VIDEO)
x=gauge.cursor(roi,t,VIDEO)
for start,samples in [(102,[646,647,648,679,680]),(182,[1156,1157,1166,1185,1235]),
                      (222,[1473,1474,1481,1482,1510,1512]),(262,[1575,1590,1596])]:
    for i in samples:
        print(i,round(start+(float(x[i])-14)*38/555,3))
