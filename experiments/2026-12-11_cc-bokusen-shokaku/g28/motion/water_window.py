"""Compare water clone HP visibility in unpaused 8 Hz intervals. Never imported by battle."""
import sys,json
from pathlib import Path
sys.path.insert(0,"g28/motion")
from viewer import simulate,f
import cv2 as cv

# Clip, plan prefix, recorded interval anchors, inclusive/exclusive frame range, HP reference.
WINDOWS=[
 (5,"ice_c8bc","copy","shape",1527,1538,373,201),
 (6,"ice_f8c0","copy","shape",1533,1544,426,189),
 (7,"ice_9cde","clone","gap2b",1504,1537,426,189),
 (9,"ice_bb9f","copy","shape",1582,1595,426,189),
 (10,"ice_8001","copy","shape",1578,1591,426,189)]

def missing(widths):
    return next((j for j in range(len(widths)-1) if max(widths[j:j+2])<12),None)

def measure(row):
    i,prefix,begin,end,left,right,x,y=row
    root=Path("../../tmp/cc")
    key,=[k for k in f.ev.observations(f.PANELS["ice"]) if k.startswith(prefix)]
    record=root/"seven"/"attempts"/("/".join(key.split("_")[1:])+".json")
    video=root/f"water{i}.mp4"
    rows=json.loads(record.read_text("utf-8-sig"))["rows"]
    a=next(r["game_t"] for r in rows if r["id"]==begin)
    b=next(r["game_t"] for r in rows if r["id"]==end)
    cap=cv.VideoCapture(str(video))
    widths=[]
    try:
        if cap.get(5)!=8 or abs((right-left)/8-(b-a))>.13:
            raise ValueError((i,a,b))
        cap.set(1,left)
        for j in range(left,right):
            ok,im=cap.read()
            if not ok or im.shape[:2]!=(450,800) or (im[20:45,737:773].min(2)>180).sum()<200:
                raise ValueError((i,j))
            blue,_,red=im[y,x-22:x+22].astype(int).T
            widths.append(int(((blue-red>35)&(blue>145)).sum()))
    finally:
        cap.release()
    lost=missing(widths)
    return dict(video=video.name,key=key,mtime_delta=video.stat().st_mtime-record.stat().st_mtime,
                start=a,end=b,widths=widths,frame=None if lost is None else left+lost,
                loss=None if lost is None else a+(b-a)*lost/(right-left))

def compare(row,mode):
    plan=f.plan_for(f.PANELS["ice"],row["key"])
    log=simulate(plan,row["end"]+.1,mode)["log"]
    events=[e for e in log if e.get("target",e.get("name"))=="水影" and
            e["event"] in ("aim","writer","hit","immune","entry","death","deploy","impact")]
    death=next((e["t"] for e in events if e["event"]=="death" and e["t"]<=row["end"]),None)
    return dict(events=events,death=death,matched=(row["loss"] is None)==(death is None),
                delta_f=None if death is None or row["loss"] is None else 30*(death-row["loss"]))

if __name__=="__main__":
    rows=[measure(r) for r in WINDOWS]
    out=dict(observed=rows,trials={})
    for mode in sys.argv[2:]:
        out["trials"][mode]=cases=[compare(row,mode) for row in rows]
        print(mode,sum(q["matched"] for q in cases),[q["death"] for q in cases],flush=True)
    Path(sys.argv[1]).write_text(json.dumps(out,ensure_ascii=False,indent=1),"utf8")

