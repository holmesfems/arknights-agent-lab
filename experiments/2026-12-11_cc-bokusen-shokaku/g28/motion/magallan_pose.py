"""Check attack onset against the flash using only contiguous camera images."""
from magallan_marks import window,Path,sys,json,np
import cv2 as cv

def pose(frames,i):
    # Match the operator's head and pack to a reference from before the swing.
    if any(j not in frames for j in range(i-27,i+1)):return None
    patch=frames[i-27][40:74,32:86]
    dx=[]
    for j in range(i-27,i):
        scores=cv.matchTemplate(frames[j][34:80,15:100],patch,cv.TM_CCOEFF_NORMED)
        dx.append(cv.minMaxLoc(scores)[3][0]-17)
    for j in range(3,len(dx)-2):
        if max(abs(x) for x in dx[j-3:j])<=1 and dx[j]<=-1 and dx[j+1]<=-3 and dx[j+2]<=-5:
            return dict(first=i-27+j,frames=27-j,shift=dx)
    return None

def measure(k,marks):
    def body(im):return im[222:334,460:590].copy()
    frames={i:m for action in ("mag","to59") for t,i,_,m in window(k,action,body)}
    return [pose(frames,i) for t,i in marks]

if __name__=="__main__":
    data=json.loads(Path(sys.argv[1]).read_text("utf8"))
    out={k:measure(k,r["marks"]) for k,r in data.items()}
    for k,v in out.items():print(k,[m and m["frames"] for m in v])
    Path(sys.argv[2]).write_text(json.dumps(out,indent=1),"utf8")

