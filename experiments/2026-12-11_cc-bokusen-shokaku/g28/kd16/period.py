"""Read 21-37-16 at 60 fps. Visual annotations are recording indexes, never simulation inputs."""
import cv2 as cv
from pathlib import Path
import json,sys,math
import numpy as np
out=Path(__file__).resolve().parent
# DP, talent link flash, manual hit, talent hit, stone centers in the normal camera.
events=[(415,439,667,932,(1317,490),(1436,490)),
        (666,689,1634,1384,(1079,490),(1197,490)),
        (867,890,1964,2234,(960,490),(841,490)),
        (1083,1108,2554,2834,(722,490),(603,490)),
        (1319,1341,2960,3386,(612,400),(627,315))]
marks={f for row in events for f in row[:4]}
v=cv.VideoCapture(sys.argv[1])
assert v.isOpened() and (v.get(3),v.get(4),v.get(5))==(1920,1080,60)
frames={}
clock={}
widths=[]
for i in range(max(marks)+1):
    ok,im=v.read()
    assert ok
    width=int(np.median((im[811:816,1738:1920].min(2)>155).sum(1)))
    widths.append(width)
    if i in marks or i+1 in marks:frames[i]=im
v.release()
phase=np.rint(np.array(widths)/6.25).astype(int)
ticks=phase+30*np.cumsum(np.r_[False,np.diff(phase)<-15])
assert np.max(abs(np.diff(ticks)))<=3
def crop(i,pos,label):
    x,y=pos
    a=frames[i][y-132:y+48,x-99:x+99].copy()
    top=np.zeros((44,198,3),np.uint8)
    cv.putText(top,label,(6,16),0,.48,(250,250,250),1,cv.LINE_AA)
    cv.putText(top,f'v{i}    F{ticks[i]}',(6,36),0,.48,(100,225,255),1,cv.LINE_AA)
    return np.vstack([top,a])
rows=[]
grid=[]
for j,(p,l,m,a,u,w) in enumerate(events,1):
    grid.append(np.hstack([crop(p,u,f'{j}  PLACE'),crop(l,w,'LINK'),crop(m-1,u,'MANUAL before'),crop(m,u,'MANUAL hit'),crop(a-1,w,'AUTO before'),crop(a,w,'AUTO hit')]))
    P,L,M,A=map(int,ticks[[p,l,m,a]])
    rows.append(dict(pair=j,video=[p,l,m,a],dp_ticks=[P,L,M,A],link=L-P,manual=M-P,auto=A-P,auto_link=A-L))
cv.imwrite(str(out/'period.jpg'),np.vstack(grid),[cv.IMWRITE_JPEG_QUALITY,95])
result={'recording':Path(sys.argv[1]).name,'rows':rows,'rollovers':(np.flatnonzero(np.diff(phase)<-15)+1).tolist()}
for field in ('manual','auto','auto_link'):
    ds=[r[field] for r in rows]
    g=math.gcd(*(d-ds[0] for d in ds))
    result[field]=dict(gcd=g,residues={n:[d%n for d in ds] for n in range(2,13)})
    print(field,ds,g,ds[0]%g)
(out/'period.json').write_text(json.dumps(result,indent=2),'utf8')
