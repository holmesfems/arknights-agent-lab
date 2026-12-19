"""Export a short local comparison window for one of the archived 8 fps runs."""
import sys,base64
sys.path.insert(0,"g28/motion")
from water_window import WINDOWS,measure,compare,cv,Path,f
from viewer import main

def export(number,mode,output):
    row=next(x for x in WINDOWS if x[0]==number)
    obs=measure(row)
    result=compare(obs,mode)
    path=f.PANELS["ice"]/(obs["key"]+".json")
    video=Path("../../tmp/cc")/obs["video"]
    left,right=row[4:6]
    start,end=obs["start"],obs["end"]
    marks=[["録画開始",start]]
    if obs["loss"] is not None:
        marks.append(["録画 HPバー消失",obs["loss"]])
    for event in result["events"]:
        if event["event"] in ("death","immune","writer","deploy"):
            label={"death":"退場","immune":"無敵仮説","writer":"敵発射","deploy":"配置"}[event["event"]]
            mark=["予測 "+label,event["t"]]
            if mark not in marks:marks.append(mark)
    clock=[]
    images={}
    cap=cv.VideoCapture(str(video))
    try:
        cap.set(1,left)
        for i in range(left,right):
            ok,im=cap.read()
            if not ok:raise ValueError(i)
            clock.append([start+(end-start)*(i-left)/(right-left),i,i/8])
            ok,data=cv.imencode(".jpg",im,[cv.IMWRITE_JPEG_QUALITY,96])
            if not ok:raise ValueError(i)
            images[i]="data:image/jpeg;base64,"+base64.b64encode(data).decode("ascii")
    finally:
        cap.release()
    main(path,video.stem,end,mode,output,window=dict(images=images,clock=clock,
         marks=marks,focus=obs["loss"] or start))

if __name__=="__main__":
    export(int(sys.argv[1]),*sys.argv[2:])

