"""Track the stationary status ring, not the moving head of the sprite."""
import cv2 as cv
import numpy as np
from run50 import DEST,r6

# Zero-based video frames. Manually labelled release animation and damage.
CASES=[(830,666,112,833,835),(1124,666,112,1125,1127),(1136,657,192,1137,1139)]

def extract():
    cap=cv.VideoCapture(str(DEST.parents[3]/'tmp/cc/rec/run50.mp4'))
    assert cap.isOpened() and cap.get(5)==4
    rows=[]
    panels=[]
    for start,x,y,flash,hit in CASES:
        cap.set(1,start)
        samples=[]
        frames={}
        for i in range(start,hit+6):
            ok,f=cap.read()
            assert ok and f.shape==(450,800,3)
            frames[i]=f
            if i==start:
                template=f[y-6:y+6,x-6:x+6]
            _,s,_,(u,v)=cv.minMaxLoc(cv.matchTemplate(f[y-12:y+14,590:686],template,cv.TM_CCOEFF_NORMED))
            gauge=int(f[43:53,228:572].min(2).mean(0).argmax())+228
            samples.append(dict(frame=i,x=u+596,y=v+y-6,score=round(s,3),cursor=gauge))
        # Require two consecutive leftward steps. Later the template can lock on scenery.
        k=next(j for j in range(1,len(samples)-1) if samples[j+1]['x']<samples[j]['x']<x-1)
        move=samples[k]['frame']
        rows.append(dict(flash=flash,damage=hit,first_motion=move,
                         gauge_delta_px=samples[k]['cursor']-samples[flash-start]['cursor'],samples=samples))
        tiles=[]
        for i in (flash,flash+1,hit,move-1,move,move+1):
            g=frames[i][y-74:y+20,540:708].copy()
            cv.putText(g,'f%d  x%d'%(i,samples[i-start]['x']),(1,90),0,.39,(0,255,255))
            tiles.append(g)
        panels.append(np.hstack(tiles))
    cap.release()
    r6.save(DEST/'resume.json',rows,True)
    assert cv.imwrite(str(DEST/'resume.png'),np.vstack(panels))
    return rows

if __name__=='__main__':
    for row in extract():
        print(row['flash'],row['first_motion'],row['gauge_delta_px'])

