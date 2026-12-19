"""Run50 zero-based 4 fps samples. Manual coin and damage labels."""
from run50 import r6,DEST
import cv2 as cv
import numpy as np

if __name__=='__main__':
    cap=cv.VideoCapture(str(DEST.parents[3]/'tmp/cc/rec/run50.mp4'))
    assert cap.isOpened() and cap.get(5)==4
    cap.set(1,1117)
    info=[]
    tiles=[]
    shots={1119:'upper1',1126:'upper2',1131:'lower1',1138:'lower2'}
    for i in range(1117,1140):
        ok,f=cap.read()
        assert ok and f.shape==(450,800,3)
        x=int(f[43:53,232:373].min(axis=2).mean(0).argmax())+232
        info.append(dict(frame=i,cursor=x,approx=round(182+(x-227.5)*38/347,3),
                         visible_coin=shots.get(i),damage_5296=shots.get(i-1)))
        if any(abs(i-j)<=1 for j in shots):
            g=f[44:208,476:709].copy()
            cv.putText(g,'f'+str(i),(2,158),0,.48,(0,255,255))
            tiles.append(g)
    cap.release()
    DEST.mkdir(exist_ok=True)
    r6.save(DEST/'mid_clock.json',info,True)
    assert cv.imwrite(str(DEST/'mid.png'),np.vstack([np.hstack(tiles[j:j+3]) for j in range(0,12,3)]))
    print([(a['frame'],a['cursor'],a['approx']) for a in info])

