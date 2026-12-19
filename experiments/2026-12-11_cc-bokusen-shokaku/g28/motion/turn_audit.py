"""Track sorted HP bars on the unzoomed approach, without using them in combat."""
from motion_clock import recording
from pathlib import Path
import json, sys
from math import dist
from unittest.mock import patch
import cv2 as cv
import numpy as np
from viewer import f, panel
from modes import configure
import battle_stage as stage

def bars(folder, frame):
    pic=cv.imread(str(folder/f"{frame}.jpg"))
    if pic is None or pic.shape[:2]!=(540,960):
        raise ValueError((folder,frame))
    b,g,r=cv.split(pic[135:301,590:680])
    mask=((r>155)&(g>55)&(g<145)&(b<94)&(r.astype(int)-g>70)).astype("uint8")
    stats=cv.connectedComponentsWithStats(mask)[2][1:]
    return sorted(int(y+135) for x,y,w,h,a in stats if 18<w<56 and 2<=h<=7)

def observe(k):
    folder=panel.OUT/f"G3A0{k}"
    samples=[]
    for t,i,_ in recording(panel,folder.name):
        if 99.7<t<101:
            ys=bars(folder,i)
            if len(ys)==3:
                samples.append((t,i,ys))
    if len(samples)<15:
        raise ValueError("Insufficient three-bar observations")
    intervals=[]
    for rank in range(3):
        low=min(y[rank] for _,_,y in samples)
        # Allow 1px quantization and bar jitter. This is not a confidence interval.
        points=[t for t,_,y in samples if y[rank]<=low+1]
        intervals.append([min(points),max(points)])
    return dict(bounds=intervals,samples=samples)

original=stage.BaseStage._terrain_changed
def reverse_here(self,e):
    original(self,e)
    path=e["_path"]
    if (len(path)<2 or path[-1][0]!="MOVE" or path[-1][2] is not None
            or path[-2][0]!="MOVE"):
        return
    p,q=path[-1][1],path[-2][1]
    d=dist(e["pos"],p)
    if (d>stage.EPS and p==stage.cell(e["pos"]) and
            d+dist(e["pos"],q)<=dist(p,q)+stage.EPS):
        path.pop()
        e["remaining"]-=2*d

def simulate(k,reverse):
    history={}
    class Trial(f.Base):
        def hostile(self,e):
            if 99<self.t<104 and e["name"]==stage.WRITER:
                history.setdefault(e["id"],[]).append((self.t,e["pos"][1]))
            super().hostile(e)
    configure(Trial,"direct-retry")
    plan=json.loads(Path(f"g28/ranged/A0{k}.json").read_text("utf8"))
    with patch.object(stage.BaseStage,"_terrain_changed",reverse_here if reverse else original):
        b=Trial(plan,False)
        result=b.run(118,[],30)
    order=sorted(history,key=lambda key:history[key][0][1])
    return dict(turns=[min(history[key],key=lambda p:p[1])[0] for key in order],
                end=b.t,errors=result.get("errors",[]))

if __name__=="__main__":
    if "--benchmark" in sys.argv:
        import benchmark
        with patch.object(stage.BaseStage,"_terrain_changed",reverse_here):
            data=benchmark.run("direct-retry")
    else:
        data={k:dict(video=observe(k),standard=simulate(k,False),reverse=simulate(k,True))
              for k in (3,4,5)}
        for k,v in data.items():
            print(k,v["video"]["bounds"],v["standard"],v["reverse"])
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False,indent=1),"utf8")

