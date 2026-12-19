"""Local Run 50 display markers. Frames are zero-based 60 fps, not logic ticks."""
from block_order import DEST,r6
from pathlib import Path
import cv2 as cv
import numpy as np
import sys

def bar(f):
 a=f[340:366,1181:1282].astype(int);b,g,r=a.transpose(2,0,1)
 m=(r>145)&(r>g+60)&(g>b+10)
 v=m[:,:10].sum(1);y=np.argmax(np.convolve(v,np.ones(4),'valid'))
 z=m[y:y+4].sum(0)>=3
 return int(y+340),next((i for i in range(100) if not z[i:i+2].any()),100),int(v[y:y+4].sum())

def signals(f):
 b,g,r=f[250:302,1055:1105].astype(int).transpose(2,0,1)
 pink=int(((r>230)&(b>135)&(r-g>18)).sum())
 return pink
def panel(frames,ids,roi,cols,path):
    tiles=[]
    for i in ids:
        tile=cv.copyMakeBorder(frames[i][roi],22,0,0,0,cv.BORDER_CONSTANT)
        cv.putText(tile,str(i),(4,17),0,.5,(0,255,255))
        tiles.append(tile)
    assert cv.imwrite(str(DEST/path),np.vstack([np.hstack(tiles[j:j+cols]) for j in range(0,len(tiles),cols)]))

def analyse(path):
    v=cv.VideoCapture(str(path))
    assert v.isOpened() and v.get(5)==60 and v.get(3)==1920 and v.get(4)==1080
    frames={}
    for lo,hi in [(6815,6821),(10279,10480)]:
        v.set(1,lo)
        for i in range(lo,hi):
            ok,f=v.read()
            assert ok
            frames[i]=f[0:600,800:1500].copy()
    v.release()
    ref=frames[10356][343:371,569:605]
    rows=[]
    for i in range(10279,10480):
        crop=frames[i]
        f=cv.copyMakeBorder(crop,0,0,800,0,cv.BORDER_CONSTANT)
        y,w,q=bar(f)
        hand=cv.matchTemplate(crop[336:374,562:614],ref,cv.TM_CCOEFF_NORMED).max()
        rows.append(dict(i=i,y=y,width=w,coverage=q,pink=signals(f),hand=round(float(hand),3)))
    def onset(key,threshold,start,end):
        return next(r['i'] for r in rows if start<=r['i']<end and r[key]>=threshold)
    pairs=[(10299,10370),(10400,10473)]
    staff=[onset('pink',120,*p) for p in pairs]
    hand=[max((r for r in rows if lo<=r['i']<hi),key=lambda r:r['hand'])['i'] for lo,hi in pairs]
    changes=[next(r['i'] for r in rows if r['i']>=start and r['width']<=limit)
             for start,limit in [(10320,65),(10332,45),(10404,25),(10416,4)]]
    # A missing continuous red segment is not proof of zero HP.
    panel(frames,[i for j in changes for i in (j-1,j)]+[10379,10380,10439,10440],
          np.s_[285:395,338:542],4,'upper_bars.png')
    panel(frames,[i for j in (staff[0],hand[0],staff[1],hand[1]) for i in (j-8,j)],
          np.s_[226:389,218:657],2,'upper_actors.png')
    panel(frames,[10310,10314,10319,10324,10410,10414,10419,10424],
          np.s_[183:324,250:525],4,'upper_flowers.png')
    panel(frames,[6817,6818,10439,10440],np.s_[20:554,0:580],2,'upper_control.png')
    print(staff,hand,changes)
    r6.save(DEST/'upper_film.json',dict(staff=staff,hand=hand,changes=changes,rows=rows),True)

if __name__=='__main__':
    analyse(Path(sys.argv[1] if len(sys.argv)>1 else 'F:/home/videos/2026-12-11 19-09-12.mp4'))
