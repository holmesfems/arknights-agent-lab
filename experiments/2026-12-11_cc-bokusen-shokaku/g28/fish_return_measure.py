"""Recheck visual labels against natural DP. Input: 22-13-12.mp4."""
import cv2 as cv,numpy as np,json,sys
from pathlib import Path
out=Path(__file__).parent
v=cv.VideoCapture(sys.argv[1])
assert v.isOpened() and (v.get(3),v.get(4),v.get(5))==(1920,1080,60)
pairs=[(9076,9180),(9420,9525),(9776,9880),(10246,10350)]
extra=[9116,9165,9422,9510,9536]
frames={}
wanted=set(extra)
for p,q in pairs:wanted.update([p-1,p,q-1,q])
first=min(wanted)
v.set(1,first)
width=[]
for i in range(first,max(wanted)+1):
    ok,im=v.read()
    assert ok
    if i in wanted:frames[i]=im[365:612,690:970].copy()
    width.append(np.median((im[811:816,1738:1920].min(2)>155).sum(1)))
v.release()
phase=np.rint(np.array(width)/6.25).astype(int)
t=phase+30*np.cumsum(np.r_[False,np.diff(phase)<-15])
assert max(abs(np.diff(t)))<=2
rows=[]
data=[]
for p,q in pairs:
    data.append(dict(start=p,end=q,elapsed=int(t[q-first]-t[p-first])))
    panels=[]
    for f in (p-1,p,q-1,q):
        a=frames[f].copy()
        cv.putText(a,f'v{f}',(4,20),0,.55,(255,255,255),2,cv.LINE_AA)
        panels.append(a)
    rows.append(np.hstack(panels))
cv.imwrite(str(out/'fish_return.jpg'),np.vstack(rows))
result=dict(file=Path(sys.argv[1]).name,pairs=data,relative_to_9420={f:int(t[f-first]-t[9420-first]) for f in [9422,9510,9525,9536]})
(out/'fish_return.json').write_text(json.dumps(result,indent=2),'utf8')
print(result)
