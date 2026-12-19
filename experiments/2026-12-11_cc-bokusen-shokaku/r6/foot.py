"""Manual visible foot anchors, never treating the proxy as a hitbox center."""
from engine import *
import cv2 as cv, numpy as np
from convert import FILM
# Calibration from gemini_review_g275_out/scripts/phase3_micro_verify.py.
H=cv.getPerspectiveTransform(np.float32([[317,173],[1283,173],[1402,709],[198,709]]),
                             np.float32([[-.5,-.5],[9.5,-.5],[9.5,5.5],[-.5,5.5]]))
def world(x,y):
    return cv.perspectiveTransform(np.float32([[[x,y]]]),H)[0,0].tolist()

def measure(name,f,xy,q):
    x,y=xy
    v=cv.VideoCapture(str(FILM.parent/'water8.mp4' if name=='water8' else FILM/name/'battle.mp4'))
    v.set(1,f)
    ok,pic=v.read()
    assert ok
    v.release()
    im=cv.resize(pic,(1600,900))
    center=cv.perspectiveTransform(np.float32([[list(q)]]),np.linalg.inv(H))[0,0]
    cv.drawMarker(im,tuple(np.rint(center).astype(int)),(255,255,0),cv.MARKER_CROSS,20,2)
    cv.rectangle(im,(x-12,y-12),(x+12,y+12),(0,255,255),2)
    crop=im[245:530,x-154:x+154].copy()
    cv.putText(crop,name+' '+str(f),(5,23),0,.56,(255,255,255),1,cv.LINE_AA)
    distances=[dist(world(x+i,y+j),q) for i in range(-12,13) for j in range(-12,13)]
    return crop,dict(f=f,px=xy,tile=q,pos=world(x,y),distance=dist(world(x,y),q),
                     span=[min(distances),max(distances)])

if __name__=='__main__':
    rows={};cards=[]
    for n,f,x,y,col in [('G3A02',2590,1287,430,9),('G3A03',2563,1287,414,9),
                         ('D02',5670,1069,410,7),('G3A06',5555,1069,410,7),
                         ('water8',1365,1069,399,7),('G01',5641,1069,410,7),
                         ('D03',5634,1069,410,7)]:
        a,rows[n]=measure(n,f,(x,y),(col,3))
        cards.append(a)
    cards.append(np.zeros_like(cards[0]))
    cv.imwrite(str(HERE/'feet.jpg'),np.vstack([np.hstack(cards[:4]),np.hstack(cards[4:])]))
    series=[]
    for n,f in [('G3A02',2465),('G3A10',6486),('G3A10',6674),('G3A10',6861)]:
        v=cv.VideoCapture(str(FILM/n/'battle.mp4'))
        v.set(1,f)
        ok,pic=v.read()
        assert ok
        roi=pic[292:612,1180:1430].copy()
        cv.putText(roi,n+' '+str(f),(5,23),0,.55,(245,255,245),1)
        series.append(roi)
        v.release()
    cv.imwrite(str(HERE/'talents.jpg'),np.hstack(series))
    save('feet.json',rows,True)

