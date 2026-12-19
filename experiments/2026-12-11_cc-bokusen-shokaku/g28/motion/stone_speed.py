"""Measure HP bar motion in the cached full-board view. No combat overrides."""
from motion_clock import recording
from pathlib import Path
import sys,json
import numpy as np
import cv2 as cv
from viewer import panel

# r6/foot.py calibration and the observed bar-to-floor offset at row 3.
H=cv.getPerspectiveTransform(np.float32([[317,173],[1283,173],[1402,709],[198,709]])*.6,
                            np.float32([[-.5,-.5],[9.5,-.5],[9.5,5.5],[-.5,5.5]]))

def read_bars(folder,i,early):
    pic=cv.imread(str(folder/f"{i}.jpg"))
    if pic is None or pic.shape[:2]!=(540,960):
        raise ValueError((folder,i))
    left=710 if early else 590
    b,g,r=cv.split(pic[135:410,left:left+100])
    mask=((r>155)&(g>55)&(g<145)&(b<94)&(r.astype(int)-g>70)).astype("uint8")
    stats=cv.connectedComponentsWithStats(mask)[2][1:]
    rows=sorted((int(y+135),int(x+left),int(w)) for x,y,w,h,n in stats if 16<w<56 and 2<=h<=8)
    if early:
        # One bar moving down the rightmost lane. Exclude the fixed bar to its left.
        matches=[y for y,x,w in rows if 739<=x<=751 and 255<=y<=277 and w>=36]
        return matches if len(matches)==1 else []
    return [y for y,x,w in rows] if len(rows)==3 else []

def slope(rows,offset):
    times,ys=zip(*rows)
    pts=np.float32([[[480,y-offset] for y in ys]])
    world=cv.perspectiveTransform(pts,H)[0,:,1]
    return round(abs(float(np.polyfit(times,world,1)[0])),5)

def measure(k):
    folder=panel.OUT/f"G3A0{k}"
    clock=recording(panel,folder.name)
    report={}
    for label,start,end in [("multiple",39,44.5),("single",93,98),("free",100.7,104.5)]:
        samples=[]
        for t,i,_ in clock:
            if start<t<end and i%6==0:
                values=read_bars(folder,i,label=="multiple")
                if values:samples.append((t,i,values))
        if len(samples)<12:raise ValueError((k,label,len(samples)))
        tracks=[[(t,ys[j]) for t,i,ys in samples] for j in range(len(samples[0][2]))]
        report[label]=dict(samples=samples,speeds={dy:[slope(track,dy) for track in tracks] for dy in [16,22,28]})
    return report

if __name__=="__main__":
    data={k:measure(k) for k in (3,4,5)}
    for k,v in data.items():print(k,{s:(len(w["samples"]),w["speeds"][22]) for s,w in v.items()})
    Path(sys.argv[1]).write_text(json.dumps(data,indent=1),"utf8")
