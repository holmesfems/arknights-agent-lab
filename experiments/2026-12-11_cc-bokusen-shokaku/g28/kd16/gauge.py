"""Measure 1920x1080, 60 fps DP gauge at the manually labelled damage frames."""
from pathlib import Path
import cv2,json,sys
import numpy as np
out=Path(__file__).resolve().parent
data=json.loads((out/'timing.json').read_text('utf8'))
clip=data['sources'][0]
v=cv2.VideoCapture(sys.argv[1])
assert v.isOpened() and (v.get(3),v.get(4),v.get(5))==(1920,1080,60)
result=[]
for trial in clip['pairs']:
    start=trial['dp']
    v.set(1,start)
    widths=[]
    for i in range(start,trial['second_damage']+1):
        ok,img=v.read()
        assert ok
        strip=img[811:816,1738:1920].min(2)
        widths.append(int(np.median((strip>155).sum(1))))
    # ~6.25 px per game frame. Count wraps, not distinct rendered widths:
    # the empty bar near rollover can repeat across two game frames.
    phase=[round(w/6.25) for w in widths]
    wraps=[i+1 for i,d in enumerate(np.diff(widths)) if d < -90]
    marks=[0,trial['first_damage']-start,len(widths)-1]
    ticks=[30*sum(w<=i for w in wraps)+phase[i]-phase[0] for i in marks]
    result.append(dict(dp_frame=start,mark_widths=[widths[i] for i in marks],
                       phases=[phase[i] for i in marks],wraps=[start+w for w in wraps],
                       elapsed=ticks,widths=widths))
    print(start,ticks)
v.release()
(out/'gauge.json').write_text(json.dumps(result,indent=2),'utf8')
