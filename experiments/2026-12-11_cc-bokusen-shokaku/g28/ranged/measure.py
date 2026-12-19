"""Render frame audit sheets from local, unmodified 1600x900 recordings."""
from pathlib import Path
import csv,json,cv2 as cv,numpy as np
out=Path(__file__).parent
# First visible emission and first plausible contact. Visual proxies, not logic frames.
tags=[
(3,'Writer',5735,5746,(682,145,275,312),'gold'),
(4,'Writer',5773,5785,(682,145,275,312),'gold'),
(5,'Writer',5957,5969,(682,145,275,312),'gold'),
(5,'Ines S2',1226,1232,(565,95,195,324),'violet'),
(5,'Closure',1246,1251,(410,315,301,158),'red'),
(5,'Closure',3498,3503,(410,267,306,176),'red'),
(5,'Wang',1398,1409,(372,136,363,292),'black'),
(5,'Wang',3507,3515,(365,145,349,255),'black'),
(5,'Magallan',3523,3528,(457,231,262,168),'white'),
(5,'Magallan',3572,3577,(457,231,262,168),'white'),
(5,'Mantra S3 near',5719,5724,(465,110,277,200),'cyan'),
(5,'Mantra S3 far',5719,5729,(462,119,555,362),'cyan'),
(5,'Tragodia normal',1971,1973,(570,128,235,302),'effect only'),
(5,'Tragodia S3',2510,2515,(675,60,397,233),'effect only')]
sheets=[]
rows=[]
for k in (3,4,5):
    root=Path('../../tmp/cc/film')/f'G3A0{k}'
    cap=cv.VideoCapture(str(root/'battle.mp4'))
    assert (cap.get(3),cap.get(4),cap.get(5))==(1600,900,30)
    with (root/'battle.frames.csv').open(encoding='utf-8-sig') as stream:
        clock={int(r['frame']):float(r['elapsed_sec']) for r in csv.DictReader(stream)}
    for run,label,a,b,(x,y,w,h),cue in tags:
        if k!=run:continue
        marks=[a-1,a,(a+b)//2,b-1,b]
        cap.set(1,a-1)
        frames={}
        for f in range(a-1,b+1):
            ok,im=cap.read()
            assert ok
            if f not in marks:continue
            scale=min(238/w,215/h)
            pic=cv.resize(im[y:y+h,x:x+w],None,fx=scale,fy=scale)
            card=np.zeros((245,242,3),np.uint8)
            top=28+(215-pic.shape[0])//2
            left=(242-pic.shape[1])//2
            card[top:top+pic.shape[0],left:left+pic.shape[1]]=pic
            cv.putText(card,f'A0{k} {label}  {f}',(3,19),0,.51,(190,230,255),1,cv.LINE_AA)
            frames[f]=card
        sheets.append(np.hstack([frames[f] for f in marks]))
        rows.append(dict(run=k,label=label,start=a,end=b,video_s=round(a/30,3),cue=cue,
                         video_frames=b-a,wall_ms=round(1000*(clock[b]-clock[a]),1)))
    cap.release()
for n,a,b in [('writer',0,3),('shots',3,8),('arts',8,len(rows))]:
    cv.imwrite(str(out/(n+'.jpg')),np.vstack(sheets[a:b]),[cv.IMWRITE_JPEG_QUALITY,95])
(out/'measure.json').write_text(json.dumps(rows,indent=2),'utf8')
print([(r['label'],r['video_frames'],r['wall_ms']) for r in rows])

