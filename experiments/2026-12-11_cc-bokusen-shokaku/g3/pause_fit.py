"""Trial-specific measurements. Indices are zero-based frames checked visually."""
from pathlib import Path
import csv,json
import numpy as np
import cv2
base=Path(__file__).resolve().parent
# damage onset, normal view after retreat, stable fit start/end (logical F)
samples={"04":(3534,3622,21,56),"05":(3523,3606,21,56),"06":(3530,3582,21,56),
         "09":(8129,8127,21,45),"10":(8054,8127,21,45),
         "11":(8079,8158,21,45),"12":(8072,8154,21,45)}
out={}
for k,(hit,normal,start,end) in samples.items():
 id="G3P"+k
 root=base.parents[2]/"tmp/cc/film"/id
 a=list(csv.DictReader((base/(id+"_motion.csv")).open()))
 phase=np.array([round(int(r["dp_px"])*29/150) for r in a])
 x=np.array([int(r["bar_left"] or -1) for r in a])
 f=np.array([int(r["frame"]) for r in a])
 # No wrap besides those explicitly inspected during selection.
 anchor=int(phase[f==hit][0])
 ii=f>=normal
 u=phase[ii]; v=x[ii]; frames=f[ii]
 u=u+30*np.cumsum(np.diff(u,prepend=u[0])< -20)-anchor
 if u[0]<-10:u+=30
 j=(u>=start)&(u<=end)&(v>0)
 m,b=np.polyfit(u[j],v[j],1)
 x0=float(np.median(v[(u<14)&(v>0)]))
 onset=(x0-b)/m
 change=np.where((v<=x0-2)&(v>0))[0][0]
 idx=[hit,normal,int(frames[change]),int(frames[np.where(u>=25)[0][0]])]
 meta=json.loads((root/"battle.meta.json").read_text())
 out[id]=dict(frames=idx,dp_phase_at_hit=anchor,post_release_F=int(u[0]),first_shift_F=int(u[change]),x0=x0,
              slope_px_per_F=round(m,4),fit_F=round(onset,2),two_px_F=round(abs(2/m),2),
              actual_fps=meta["actual_fps"],dropped=meta["dropped"])
 cap=cv2.VideoCapture(str(root/"battle.mp4"))
 cap.set(1,min(idx))
 shots=[]
 for i in range(min(idx),idx[-1]+1):
  ok,pic=cap.read()
  if i in idx:
   tile=pic[0:274,1010:1380].copy()
   cv2.putText(tile,id+" f"+str(i),(5,20),0,.52,(0,255,255),1)
   shots.append(np.vstack([tile,pic[657:695,1230:1600]]))
 cap.release()
 assert cv2.imwrite(str(base/(id+"_evidence.jpg")),np.hstack(shots))
print(json.dumps(out,indent=2))
(base/"pause_fit.json").write_text(json.dumps(out,indent=2)+"\n")

