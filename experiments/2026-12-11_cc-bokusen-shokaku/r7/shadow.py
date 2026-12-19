"""Visual markers on local 60 fps recordings. No changes to battle clocks."""
from pathlib import Path
import sys,json
import cv2 as cv
import numpy as np

OUT=Path(__file__).resolve().parent
# recording, placement flash, airborne body, thin line/ground contact, strong flash,
# manual x,y and talent x,y, independent ellipse visible on clear floor
CASES=[
 ('21-37-16',415,429,436,439,1317,490,1436,490,False),
 ('21-37-16',666,679,687,689,1079,490,1197,490,False),
 ('21-37-16',867,879,888,890,960,490,841,490,True),
 ('21-37-16',1083,1098,1105,1108,722,490,603,490,True),
 ('21-37-16',1319,1331,1340,1341,612,400,627,315,True),
 ('21-04-21',1463,1477,1485,1487,1080,593,1079,490,True),
 ('21-04-21',2051,2063,2072,2073,960,490,841,490,True),
 ('21-14-04',932,945,953,955,1550,542,1576,655,False),
 ('21-14-04',1205,1219,1227,1229,1550,542,1576,655,False),
 ('21-14-04',1466,1480,1487,1490,1550,542,1576,655,False)]

def measure(folder,case):
    s,p,b,h,l,u,w,x,y,clear=case
    v=cv.VideoCapture(str(folder/f'2026-12-13 {s}.mp4'))
    images={}
    phases=[]
    try:
        if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60): raise ValueError(s)
        v.set(1,p)
        for i in range(p,l+1):
            ok,im=v.read()
            if not ok:raise ValueError((s,i))
            width=np.median((im[811:816,1738:1920].min(2)>155).sum(1))
            phases.append(round(width/6.25))
            if i in (p,b,h-1,h,l): images[i]=im
    finally:v.release()
    ticks=np.array(phases)+30*np.cumsum(np.r_[False,np.diff(phases)<-15])-phases[0]
    if not np.all((np.diff(ticks)>=0)&(np.diff(ticks)<=2)): raise ValueError(phases)
    def tile(i,name,a,z,fall=False):
        img=images[i]
        if fall:
            part=img[z-259:z+41,a-150:a+150]
        else:
            part=img[z-94:z+56,a-75:a+75]
        top=np.zeros((38,174,3),np.uint8)
        cv.putText(top,name,(3,14),0,.43,(240,240,240),1)
        cv.putText(top,f'v{i}   +{ticks[i-p]}F',(3,32),0,.45,(95,215,255),1)
        return np.vstack((top,cv.resize(part,(174,174),interpolation=cv.INTER_AREA)))
    line=np.hstack((tile(p,s+' PLACE',u,w),tile(b,'FALL',x,y,True),tile(h-1,'BEFORE',x,y),
                    tile(h,'SHADOW' if clear else 'LAND (overlap)',x,y),tile(l,'FLASH',x,y)))
    result=dict(video=s,frames=[p,b,h,l],phase=phases,delta_F=[int(ticks[i-p]) for i in (p,b,h,l)],
                clear_floor=clear,shadow_F=int(ticks[h-p]) if clear else None)
    return result,line

if __name__=='__main__':
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path('F:/home/videos')
    rows,panels=zip(*(measure(folder,a) for a in CASES))
    for r in rows: print(r['frames'],r['delta_F'],r['shadow_F'])
    (OUT/'shadow.json').write_text(json.dumps(rows,indent=1)+'\n','utf8')
    for group,clear in [('shadow',True),('shadow_overlap',False)]:
        grid=np.vstack([im for r,im in zip(rows,panels) if r['clear_floor']==clear])
        if not cv.imwrite(str(OUT/(group+'.jpg')),grid):raise IOError(group)

