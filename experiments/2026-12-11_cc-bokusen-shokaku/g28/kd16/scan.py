"""Measure Wang S2 automatic-stone phases from DP, using 0-based frames."""
import cv2,sys,json,math
import numpy as np
from pathlib import Path
out=Path(__file__).resolve().parent
folder=Path(sys.argv[1])
cases=[
    ('21-04-21',[(750,761,1787),(1464,1487,2292),(2052,2073,3072),
                  (2601,2623,2683),(3153,3176,3236)]),
    ('21-14-04',[(932,955,1015),(1205,1229,1289),(1466,1490,1550)])]
rows=[]
for label,events in cases:
    v=cv2.VideoCapture(str(folder/f'2026-12-13 {label}.mp4'))
    assert v.isOpened() and (v.get(3),v.get(4),v.get(5))==(1920,1080,60)
    marks=set(i for trial in events for i in trial)
    first=min(marks)
    v.set(1,first)
    ticks={}
    wraps=prev=0
    for i in range(first,max(marks)+1):
        ok,a=v.read()
        assert ok
        width=np.median((a[811:816,1738:1920].min(2)>155).sum(1))
        p=round(width/6.25)
        if prev-p>15:wraps+=1
        prev=p
        if i in marks:ticks[i]=30*wraps+p
    v.release()
    for origin,flash,hit in events:
        rows.append(dict(video=label,placed=origin,line_flash=flash,damage=hit,
                         phase=[ticks[k]%30 for k in (origin,flash,hit)],
                         link_F=ticks[flash]-ticks[origin],after_link_F=ticks[hit]-ticks[flash]))
elapsed=[x['after_link_F'] for x in rows]
def candidates(offset):
    g=math.gcd(*(t-offset for t in elapsed))
    return [n for n in range(1,g+1) if g%n==0]
report=dict(rows=rows,from_link=candidates(0),from_ready=candidates(30))
print(elapsed,report['from_link'],report['from_ready'])
(out/'scan.json').write_text(json.dumps(report,indent=2),'utf8')
