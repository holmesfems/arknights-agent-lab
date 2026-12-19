"""Local 4fps extracts for the two upper-gate throws and the later pair."""
from run50 import DEST
import cv2 as cv
import numpy as np

def extract():
    v=cv.VideoCapture(str(DEST.parents[3]/'tmp/cc/rec/run50.mp4'))
    assert v.isOpened() and v.get(5)==4
    tiles=[]
    for i in (798,802,829,833,835,840,1474,1488,1490):
        v.set(1,i)
        ok,f=v.read()
        assert ok and f.shape==(450,800,3)
        tile=f[28:196,474:705].copy()
        cv.putText(tile,'f'+str(i),(1,164),0,.46,(0,255,255))
        tiles.append(tile)
    v.release()
    DEST.mkdir(exist_ok=True)
    assert cv.imwrite(str(DEST/'coin_film.png'),np.vstack([np.hstack(tiles[i:i+3]) for i in range(0,9,3)]))
if __name__=='__main__':
    extract()
