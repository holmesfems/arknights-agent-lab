"""Complete Horn event pairs across the takeover. Video measurements only."""
from pathlib import Path
import csv,sys
import cv2 as cv
import numpy as np
from late_sync import frames
from takeover import extract

def read_third(path):
    signal=extract(path)
    # First post-pause blast plus five following blasts, all measured in
    # video frames. The prior shot was already in flight at the pause.
    onsets=[]
    previous=None
    for i,m in enumerate(frames(path,10995,11730-10995),10995):
        n=cv.countNonZero(cv.compare(cv.cvtColor(m[170:735,930:1620],cv.COLOR_BGR2GRAY),241,cv.CMP_GE))
        if previous is not None and previous<9000<=n:onsets.append(i)
        previous=n
    # Brief secondary flashes are part of the same explosion.
    primary=[i for i in onsets if not any(0<i-j<60 for j in onsets)]
    if len(primary)!=6:raise ValueError(onsets)
    return primary,signal['ammo'],signal['foe']

def measure(path):
    # Fixed crop on row 1, tracking the red enemy HP as it moves left.
    for i,m in enumerate(frames(path,9250,330),9250):
        b,g,r=m[414:420,890:1400].astype(np.int16).transpose(2,0,1)
        mask=((r>130)&(r>g+40)&(r>b+70)).sum(axis=0)>=4
        x=np.flatnonzero(mask)
        yield i,int(x[0])+890 if len(x) else None,len(x)

def losses(rows):
    w=[r[2] for r in rows]
    return [rows[i][0] for i in range(3,len(w)-2) if w[i-1]-w[i]>=5
            and min(w[i-3:i])-max(w[i:i+3])>=5]

def run(out,p3,p4):
    out.mkdir(parents=True,exist_ok=True)
    primary,ammo,foe=read_third(p3)
    with (out/'third.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['shot','launch_image','impact_image','kind'])
        w.writerow([46,'',primary[0],'pause'])
        for n,(a,b) in enumerate(zip(ammo,primary[1:],strict=True),47):
            w.writerow([n,a,b,'ammo'])
        # Direct melee has no separate projectile. HP only measures contact.
        for n,b in enumerate(foe,52):w.writerow([n,'',b,'melee'])
    rows=list(measure(p4))
    with (out/'health.csv').open('w',newline='') as f:
        csv.writer(f).writerows([['image','left','width'],*rows])
    print(primary,ammo,foe,losses(rows))

if __name__=='__main__':run(*map(Path,sys.argv[1:]))

