"""Offline Run 50 evidence. Hand-read counters and constrained colour candidates."""
import cv2 as cv
import numpy as np
from run50 import DEST, r6

def bars(frame):
    b,g,r=frame[110:244,454:575].astype(float).transpose(2,0,1)
    mask=((r>134)&(g<161)&(r-g>58)&(g-b>8)).astype('uint8')
    stats=cv.connectedComponentsWithStats(mask)[2][1:]
    return [(int(x+454),int(y+110),int(w)) for x,y,w,h,q in stats
            if w>=5 and h<7 and q>w*1.4]

def extract(path):
    v=cv.VideoCapture(str(path))
    assert v.isOpened() and abs(v.get(5)-4)<1e-5
    v.set(1,703)
    chosen=[704,708,716,724,732,740,741,750,760,771,772,775]
    tiles=[]
    data=[]
    for i in range(703,776):
        ok,f=v.read()
        assert ok and f.shape==(450,800,3)
        # Broad ROI includes other entities. No HP or identity inferred from colour alone.
        data.append(dict(frame=i,bars=bars(f)))
        if i in chosen:
            tile=f[38:253,425:649].copy()
            tile[:27,:45]=f[:27,338:383]
            cv.putText(tile,'f'+str(i),(2,207),0,.5,(0,255,255))
            tiles.append(tile)
    v.release()
    DEST.mkdir(exist_ok=True)
    assert cv.imwrite(str(DEST/'lower.png'),np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,12,4)]))
    r6.save(DEST/'bars.json',data,True)

if __name__=='__main__':
    extract(DEST.parents[3]/'tmp/cc/rec/run50.mp4')

