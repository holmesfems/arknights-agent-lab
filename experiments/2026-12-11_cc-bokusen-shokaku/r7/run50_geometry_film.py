"""4 fps Run 50. Follow the lower enemy's foot marker across its animation changes."""
import cv2 as cv
import numpy as np
from run50 import DEST,r6

if __name__=='__main__':
    cap=cv.VideoCapture(str(DEST.parents[3]/'tmp/cc/rec/run50.mp4'))
    assert cap.isOpened() and cap.get(5)==4
    cap.set(1,1119)
    frames={i:cap.read()[1] for i in range(1119,1160)}
    cap.release()
    rows=[]
    panels=[]
    for i,f in frames.items():
        ref,x=(1122,686) if i<1129 else (1136,657) if i<1145 else (1150,637)
        tpl=frames[ref][186:198,x-6:x+6]
        _,score,_,(left,top)=cv.minMaxLoc(cv.matchTemplate(f[181:204,613:711],tpl,cv.TM_CCOEFF_NORMED))
        rows.append(dict(frame=i,ref=ref,x=left+619 if score>=.45 else None,y=top+187 if score>=.45 else None,score=round(score,3)))
        if i in (1120,1122,1124,1126,1128,1130,1137,1142,1143,1145,1147,1150,1153,1154,1155):
            g=f[119:211,562:730].copy()
            cv.putText(g,'f%d x%d'%(i,left+619),(1,90),0,.39,(0,255,255))
            panels.append(g)
            print(rows[-1])
    r6.save(DEST/'geometry_film.json',rows,True)
    assert cv.imwrite(str(DEST/'geometry_film.png'),np.vstack([np.hstack(panels[i:i+5]) for i in range(0,15,5)]))
