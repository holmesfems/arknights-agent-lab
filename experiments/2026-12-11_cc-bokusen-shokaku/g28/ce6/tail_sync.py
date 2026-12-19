"""Replay takeover measurements and inspect repeated images around 2x outliers."""
from late_sync import audit,frames
from tail_audit import FORWARD
from pathlib import Path
import sys,csv,cv2 as cv

def run(out,p1,p2,p3,p4):
    with (out/'sampling.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['clip','shot','image','game_F','difference','muzzle','blast'])
        for clip,path,origin in [(2,p2,891),(4,p4,917)]:
            for shot,t in [(15,1537),(19,1846)]:
                previous=None
                for i,m in enumerate(frames(path,origin+t-4,20),t-4):
                    a=cv.cvtColor(m[215:725,650:1570],cv.COLOR_BGR2GRAY)
                    if previous is not None:
                        delta=cv.absdiff(a,previous).mean()
                        w.writerow([clip,shot,i+origin,i,round(delta,3),
                                    int((a[60:270,90:220]>=241).sum()),int((a[:,280:]>=241).sum())])
                    previous=a
    audit(out,[p1,p3,p4],FORWARD)

if __name__=='__main__':run(*map(Path,sys.argv[1:]))

