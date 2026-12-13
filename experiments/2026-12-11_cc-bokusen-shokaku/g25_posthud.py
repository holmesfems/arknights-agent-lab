"""Post-evaluation spot check only. Does not replace the sealed observations."""
from g25_data_hud import CACHE, OUT, cv2, np, train, cuts, identify, csv_rows, dump, read
from g25_freeze import verify

verify()
templates=train(8)
sheet=[]
data={}
for name,trial in read(OUT/"holdout/observed.json").items():
    base=CACHE/"film"/name
    rows=[dict(vid_t=float(r["elapsed_sec"])) for r in csv_rows(base/"battle.frames.csv")]
    marks=cuts(name,rows)
    cap=cv2.VideoCapture(str(base/"battle.mp4"))
    data[name]=[]
    for n in [len(marks)//2,len(marks)-2,len(marks)-1]:
        frame,ref,step=marks[n]
        cap.set(cv2.CAP_PROP_POS_FRAMES,frame-8)
        ok,f=cap.read()
        assert ok
        hud=[identify(f,k,templates) for k in ("kills","dp","slots")]
        data[name].append(dict(frame=frame-8,step=step,log=ref,hud=hud))
        tile=np.hstack([f[:120,590:1000],f[608:728,1420:1600]])
        cv2.putText(tile,f"{name} {frame-8} {step}",(8,102),0,.65,(0,255,0),2)
        sheet.append(tile)
    cap.release()
dump(OUT/"posthud.json",data)
cv2.imwrite(str(OUT/"posthud.jpg"),np.vstack(sheet))
