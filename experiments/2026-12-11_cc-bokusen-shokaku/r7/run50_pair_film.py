"""Hand-labelled coin centres plus gauge samples, 800x450 4fps, zero based."""
from run50 import r6, DEST
import cv2 as cv
import numpy as np

PANELS=(1474,1484,1488,1500,1504,1507,1510,1514,1515,1516,1517,1520)
# x in the fixed camera only. None means unreadable. No image-based ID assignment.
CENTRES={1488:[587,581],1500:[572,563],1510:[616,665],
         1514:[585,632],1515:[570,611],1516:[None,491]}
def extract():
    cap=cv.VideoCapture(str(DEST.parents[3]/'tmp/cc/rec/run50.mp4'))
    assert cap.isOpened() and cap.get(5)==4
    cap.set(1,1472)
    info=[]
    tiles=[]
    for i in range(1472,1528):
        ok,f=cap.read()
        assert ok and f.shape==(450,800,3)
        if i not in range(1495,1499):
            x=int(f[43:53,430:508].min(axis=2).mean(axis=0).argmax())+430
            info.append(dict(frame=i,cursor=x,approx=round(222+(x-227.5)*38/347,3),
                             coin_x=CENTRES.get(i)))
        if i in PANELS:
            g=f[38:213,397:708].copy()
            cv.putText(g,'f'+str(i),(2,170),0,.48,(0,255,255))
            tiles.append(g)
    cap.release()
    DEST.mkdir(exist_ok=True)
    r6.save(DEST/'pair_clock.json',info,True)
    assert cv.imwrite(str(DEST/'pair.png'),np.vstack([np.hstack(tiles[i:i+3]) for i in range(0,12,3)]))
if __name__=='__main__':
    extract()
