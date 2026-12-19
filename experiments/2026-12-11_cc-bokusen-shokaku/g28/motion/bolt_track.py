"""Optical estimate from the labeled G3A shots. Never read by combat."""
import sys,json
sys.path.insert(0,"g28/motion")
from viewer import panel,Path,recording
import cv2 as cv
import numpy as np

def peaks(im,prev):
    b,g,r=cv.split(im)
    db,dg,dr=cv.split(im.astype("int16")-prev)
    mask=((r>143)&(g>135)&(r>b)&(dr>40)&(dg>35)).astype("uint8")
    return [(float(x+w/2),float(y+h/2),int(n)) for x,y,w,h,n in cv.connectedComponentsWithStats(mask)[2][1:] if n>=15]

def project(point,start,end):
    ray=np.array(end,dtype=float)-start
    diff=np.array(point,dtype=float)-start
    s=float(diff@ray/(ray@ray))
    return s,float(np.linalg.norm(diff-s*ray))

def audit(obs):
    folder=panel.OUT/("G3A%02d"%obs["run"])
    clock={i:t for t,i,_ in recording(panel,folder.name)}
    lo,hi=obs["start"],obs["end"]
    images=[cv.imread(str(folder/f"{i}.jpg")) for i in range(lo-1,hi+1)]
    if any(p is None or p.shape[:2]!=(540,960) for p in images):raise ValueError(folder)
    candidates=[peaks(now,old) for old,now in zip(images,images[1:])]
    def flash(seq,x,y):
        return max((v for v in seq if np.hypot(v[0]-x,v[1]-y)<18),key=lambda v:v[2])[:2]
    start=flash(candidates[0],506,243)
    end=flash(candidates[-1],449,134)
    points=[]
    for j,seq in enumerate(candidates[1:-1],1):
        line=[]
        for x,y,n in seq:
            fraction,off=project([x,y],start,end)
            if .12<fraction<.91 and off<8:line.append((off,fraction,x,y,n))
        if line:
            off,s,x,y,n=min(line)
            points.append(dict(i=j,t=clock[lo+j],x=x,y=y,s=s,off=off,n=n))
    if len(points)<4:raise ValueError(points)
    ts=np.array([(v["t"]-clock[lo])*30 for v in points])
    ss=np.array([v["s"] for v in points])
    slope,offset=np.polyfit(ts,ss,1)
    if not np.all(np.diff(ss)>0):raise ValueError(points)
    return dict(start=start,end=end,samples=points,flash_t=clock[lo],hit_t=clock[hi],
                departure_F=float(-offset/slope),transit_F=float(1/slope),
                arrival_F=float((1-offset)/slope),rms_px=float(np.linalg.norm(np.subtract(end,start))*np.sqrt(np.mean((ss-ts*slope-offset)**2))))
if __name__=="__main__":
    data={}
    for obs in json.loads(Path("g28/ranged/measure.json").read_text("utf8")):
        if obs["label"]!="Writer":continue
        a=data[obs["run"]]=audit(obs)
        print(obs["run"],[v["i"] for v in a["samples"]],{k:round(v,2) for k,v in a.items() if isinstance(v,float)})
    Path(sys.argv[1]).write_text(json.dumps(data,indent=1),"utf8")
