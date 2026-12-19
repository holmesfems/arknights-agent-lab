"""Rebuild Run50 observation intervals independently of R7. Input clip is 4 fps."""
import sys,json
from pathlib import Path
import cv2 as cv
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import gauge
OUT=ROOT/'r7/goal5'
VIDEO=ROOT.parents[1]/'tmp/cc/rec/run50.mp4'
# First visible frame for each count, reviewed in adjacent pairs. Jumps share one interval.
EDGES=list(map(int,"246 263 306 307 308 327 354 355 377 380 394 430 546 668 672 696 699 705 707 708 708 741 772 842 846 847 848 852 1063 1090 1123 1125 1185 1233 1234 1234 1235 1235 1235 1236 1238 1271 1377 1414 1443 1506 1619 1646 1649 1653 1655 1670 1714 1729 1736 1875 1892".split()))
# Cursor reversals containing a count change. Other edges are on forward segments.
def clock(j,x):
    for first,last,full in [(246,253,20),(842,849,140),(1088,1095,180),(1371,1378,220)]:
        if first<=j<=last:
            return full+2*(569-x)/555
    cycle=sum(j>=a for a in [254,480,641,850,1096,1379,1573,1804])
    return cycle*40-18+38*(x-14)/555

def main():
    OUT.mkdir(exist_ok=True)
    cap=cv.VideoCapture(str(VIDEO))
    if (cap.get(5),cap.get(3),cap.get(4))!=(4,800,450):raise ValueError(VIDEO)
    indices={i for j in EDGES for i in (j-1,j)}
    frames={}
    for i in range(max(indices)+1):
        if not cap.grab():raise ValueError(i)
        if i in indices: frames[i]=cap.retrieve()[1]
    cap.release()
    rows=[];tiles=[]
    for n,j in enumerate(EDGES,1):
        pair=[frames[j-1],frames[j]]
        xs=gauge.cursor(np.array([cv.resize(f[41:54,219:584],(585,22)) for f in pair]),np.arange(2),None)
        lo,hi=[round(clock(i,x),3) for i,x in zip([j-1,j],xs)]
        if not 0<=hi-lo<.5:raise ValueError((n,lo,hi))
        rows.append(dict(n=n,frame=j,lo=lo,hi=hi,cursor=xs.tolist()))
        tile=np.zeros((53,224,3),np.uint8)
        cv.putText(tile,f'{n:02}   f{j}   {hi:.2f}s',(5,17),0,.51,(128,225,255))
        tile[21:]=cv.resize(np.hstack([f[10:26,333:389] for f in pair]),(224,32))
        tiles.append(tile)
    assert cv.imwrite(str(OUT/'hud.png'),np.vstack([np.hstack(tiles[i:i+3]) for i in range(0,57,3)]))
    (OUT/'hud.json').write_text(json.dumps(rows,indent=1),'utf8')
if __name__=='__main__':main()
