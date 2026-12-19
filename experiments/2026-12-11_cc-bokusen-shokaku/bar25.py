"""JP and Bilibili 39810040170 use different HUD scales. Read a normal-view cursor."""
import numpy as np,cv2
from pathlib import Path
SRC=Path('F:/home/downloads/39810040170-1-192.mp4')
def clock25(img,n,source=True):
    x0,y0,x1,y1=(391,63,893,75) if source else (455,87,1148,101)
    roi=img[y0:y1,x0:x1].astype('f')
    blue=roi[:,:,:2].mean(axis=(0,2))
    red=roi[3:9,:,2].mean(0)-roi[3:9,:,0].mean(0)
    rate=blue-.5*(np.roll(blue,4)+np.roll(blue,-4))+.35*(np.roll(red,6)-np.roll(red,-6))
    rate[(np.roll(red,6)<30)|(blue<50)]=0
    rate[:6]=rate[-6:]=0
    k=int(np.argmax(rate))
    return round(n*40-18+(k+.5)*38/(x1-x0),3),round(float(rate[k]))
def inspect25(frames,n,source=SRC):
    cap=cv2.VideoCapture(str(source))
    for f in frames:
        cap.set(1,f)
        ok,img=cap.read()
        if ok: print(f,*clock25(img,n,source==SRC))
    cap.release()
if __name__=='__main__':
    inspect25([3009,3055,3161,3210,3320,3509,3535,3667,3769,3784,3932,4020,4053,4335,4494,4627,4701,4746],3)
