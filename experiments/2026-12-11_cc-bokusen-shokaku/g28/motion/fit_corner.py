"""Estimate first diagonal using relative face motion in A03-A05 without enemy IDs."""
import cv2 as cv
import numpy as np
from motion_clock import recording
from viewer import panel,sys,Path,json
from stone_speed import H

def sample(k):
    name=f'G3A{k:02}'
    folder=panel.OUT/name
    # Annotation from A05. Same orientation throughout this section.
    ref=cv.imread(str(panel.OUT/'G3A05/1124.jpg'),0)[237:281,473:506]
    rows=[]
    for t,i,_ in recording(panel,name):
        if not 8.4<t<14.5:continue
        pic=cv.imread(str(folder/f'{i}.jpg'),0)
        _,score,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(pic[170:420,360:660],ref,cv.TM_CCOEFF_NORMED))
        if score<.76:continue
        rows.append([t,i,x+379,y+217,round(score,3)])
    return rows

def fit(rows,dx=0,dy=0):
    t,_,x,y,_=np.asarray(rows).T
    a,c=cv.perspectiveTransform(np.float32([np.stack([x+dx,y+dy],axis=-1)]),H)[0].T
    upright=(8.4<t)&(t<9.9)
    horizontal=(10.4<t)&(t<12.2)
    diagonal=(12.95<t)&(t<14.35)
    if min(map(np.count_nonzero,(upright,horizontal,diagonal)))<10:raise ValueError("insufficient samples")
    # Vertical and horizontal legs anchor column 6 and row 3. Fit direction
    # independently of the timestamp to avoid inferring speed from pauses.
    a=a-np.median(a[upright])+6
    c=c-np.median(c[horizontal])+3
    slope,bias=np.polyfit(a[diagonal],c[diagonal],1)
    # Fixed speeds from the model, not an independent measurement of ASPD.
    window=(12.9<t)&(t<14.5)
    length=np.hypot(a[window]-4.4,c[window]-3)
    def residual(r):
        intercept=length-.6*t[window]+.18*np.maximum(t[window]-r,0)
        return np.std(intercept),r,-np.mean(intercept)/.6
    _,slow,turn=min(residual(i/30) for i in range(396,432))
    return dict(turn_t=round(float(turn),4),slow_t=round(slow,4),
                slow_y=round(float(3-.6*(slow-turn)/np.hypot(1,1.4)),4),
                n=int(sum(diagonal)),turn_x=round(float((3-bias)/slope),4),
                slope=round(float(slope),4),offset_from_slope=round(float(1/slope-1),4),
                residual=round(float(np.std((c-slope*a)[diagonal])),4))

if __name__=='__main__':
    report={}
    for k in (3,4,5):
        rows=sample(k)
        tests=[fit(rows,x,y) for x in (-5,0,5) for y in (-8,0,8)]
        print(k,fit(rows),[min(m[key] for m in tests) for key in ('turn_x','offset_from_slope')],
              [max(m[key] for m in tests) for key in ('turn_x','offset_from_slope')])
        report[k]=dict(points=rows,fit=fit(rows),sensitivity=tests)
    Path(sys.argv[1]).write_text(json.dumps(report,indent=1),"utf8")
