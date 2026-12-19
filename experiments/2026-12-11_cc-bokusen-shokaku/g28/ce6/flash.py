"""CE-6 Horn visual events. No simulation files are used to detect flashes."""
from pathlib import Path
import sys,csv
# 0-based video samples. Region brightness onsets reviewed against the video.
# Each sequence corresponds to a group of shots separated by downtime or manual skill changes.
GROUPS=[
('normal',[167.5,252.5,337,422,507,592.5,677.5,762,847.5],
          [187,263,348,433,518.5,603.5,688,778,858.5]),
('S2',[920.5,1225,1334,1419,1504],[933.5,1245,1351.5,1438,1524]),
('volley',[1538],[1546.5]),
('normal',[1591,1676.5,1761,1846,1931.5,2016,2101,2186,2271.5,2356,2590.5,2675.5,2760.5,2845.5],
          [1611,1686.5,1773,1858,1941.5,2028,2119.5,2199,2282,2367,2613.5,2693,2773.5,2858.5]),
('S2',[3285.5,3370.5,3455.5,3540.5,3625.5,3710.5],[3305.5,3383.5,3467,3553,3638,3723]),
('volley',[3738],[3750]),
('revived',[4262.5,4334.5,4404.5,4476,4547],[4286,4352,4417.5,4487,4557]),
('S2',[4864,4934.5,5006,5097.5,5169],[4887,4952,5017.5,5121,5187.5]),
('volley',[5206],[5219])]
def observations():
    return [(name,a,b) for name,starts,ends in GROUPS for a,b in zip(starts,ends,strict=True)]

def extract(video):
    import cv2 as cv
    import numpy as np
    v=cv.VideoCapture(str(video))
    if (v.get(3),v.get(4))!=(1920,1080) or abs(v.get(5)-60)>.01:raise ValueError('expected 1080p60')
    try:
        for i in range(10940):
            if not v.grab():raise EOFError(i)
            if i<700:continue
            m=v.retrieve()[1]
            lum=cv.cvtColor(m[165:885,610:1570],cv.COLOR_BGR2GRAY)
            yield cv.resize((lum>=241).astype('float32'),(96,72),interpolation=cv.INTER_AREA).astype('float16')
    finally:v.release()

def detect(samples):
    import numpy as np
    def edges(a,t):
        on=np.array(a)>=t
        return [int(i)+700 for i in np.flatnonzero(on & ~np.roll(on,1)) if on[i:i+2].all()]
    muzzle=[];area=[]
    for s in samples:
        muzzle.append(s[11:32,13:26].sum(dtype=float))
        area.append(s[5:56,32:].sum(dtype=float))
    return {'muzzle':edges(muzzle,5),'area':edges(area,90)}
if __name__=='__main__':
    with Path(sys.argv[2]).open('w',newline='',encoding='utf8') as f:
        out=csv.writer(f)
        out.writerow(['region','video','frame'])
        for key,seq in detect(extract(sys.argv[1])).items():
            for i in seq:out.writerow([key,i,(i-480)/2])
