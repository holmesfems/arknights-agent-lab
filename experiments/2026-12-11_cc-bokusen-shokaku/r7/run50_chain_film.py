"""Extract existing 4fps counter, flying group, and Suzuran cues from Run 50."""
import cv2 as cv
import numpy as np
from run50 import DEST

def extract():
    v=cv.VideoCapture(str(DEST.parents[3]/'tmp/cc/rec/run50.mp4'))
    assert v.isOpened() and v.get(5)==4
    DEST.mkdir(exist_ok=True)
    for name,indices,cols,box in [
        ('flight',[696,704,705,706,707,708],3,(537,118,231,203)),
        ('suzu',[709,710,711,712,716,717,718,719],4,(383,92,178,138))]:
        tiles=[]
        for i in indices:
            v.set(1,i)
            ok,f=v.read()
            assert ok and f.shape==(450,800,3)
            x,y,w,h=box
            tile=f[y:y+h,x:x+w].copy()
            if name=='flight':
                tile[:26,:45]=f[:26,338:383]
            cv.putText(tile,'f'+str(i),(1,h-4),0,.46,(0,255,255))
            tiles.append(tile)
        assert cv.imwrite(str(DEST/('chain_'+name+'.png')),
                          np.vstack([np.hstack(tiles[i:i+cols]) for i in range(0,len(tiles),cols)]))
    v.release()
if __name__=='__main__':
    extract()
