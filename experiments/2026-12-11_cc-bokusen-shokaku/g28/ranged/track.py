from pathlib import Path
import cv2 as cv,json
out=Path(__file__).resolve().parent
data={}
for k,f in [(3,5735),(4,5773),(5,5957)]:
    cap=cv.VideoCapture(str(Path('../../tmp/cc/film')/f'G3A0{k}/battle.mp4'))
    cap.set(1,f-32)
    seq=[cv.cvtColor(cap.read()[1],cv.COLOR_BGR2GRAY) for _ in range(33)]
    cap.release()
    ref=seq[-14][325:391,864:927]
    data[k]=[]
    for j,img in enumerate(seq):
        _,score,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(img[300:420,815:985],ref,cv.TM_CCOEFF_NORMED))
        data[k].append(dict(frame=f-32+j,dx=x+815-864,dy=y+300-325,score=round(score,3)))
    print(k,[(q['dx'],q['dy'],round(q['score'],1)) for q in data[k]])
(out/'tracking.json').write_text(json.dumps(data,indent=1),'utf8')
