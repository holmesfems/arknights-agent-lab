"""Read 8 fps HUD transitions and compare pre-release state. Offline diagnostics only."""
import sys,json
from pathlib import Path
sys.path.insert(0,"g28/motion")
from archive_target import change,cv,f,counted
from archive_g3 import dump
from modes import configure

# BLK read manually on the selected cage. All cards show HP 2/2.
CASES=[(12,"ice_5a30",1398,1444,1522,8),(1,"ice_6aab",1397,1443,1528,6),(2,"ice_e6bf",1396,1441,1526,8)]
MODES=("tile","imprint-nerve","local-expose","tile-primary","nerve-primary","local-primary")

def observe(row):
    n,prefix,left,right,card,capacity=row
    key,=[k for k in f.ev.observations(f.PANELS["ice"]) if k.startswith(prefix)]
    root=Path("../../tmp/cc")
    record=root/"seven"/"attempts"/("/".join(key.split("_")[1:])+".json")
    video=root/f"water{n}.mp4"
    rows=json.loads(record.read_text("utf-8-sig"))["rows"]
    clocks={x["id"]:x["game_t"] for x in rows}
    a,b=clocks["trago_again"],clocks["bird_sync"]
    video_clock=abs(video.stat().st_mtime-record.stat().st_mtime)
    cap=cv.VideoCapture(str(video))
    series=[]
    try:
        if cap.get(5)!=8 or abs((right-left)/8-(b-a))>.15:raise ValueError(key)
        cap.set(1,left)
        for i in range(left,right):
            ok,im=cap.read()
            if not ok or im.shape[:2]!=(450,800):raise ValueError((key,i))
            if (im[20:45,737:773].min(2)>180).sum()<200:raise ValueError("paused")
            series.append((a+(b-a)*(i-left)/(right-left),i,im[10:27,352:364].copy(),None))
        cap.set(1,card)
        ok,im=cap.read()
        if not ok or (im[203:211,:200,0]>175).sum()<400:raise ValueError("missing selection")
    finally:cap.release()
    # The first frame may still read 13. Require a stable 14 before 15.
    transition=change(series[3:])
    if not transition:raise ValueError("no stable counter edge")
    return dict(key=key,video=video.name,mtime_difference=video_clock,kill=transition,
                card=card,capacity=capacity,hp=2,release=clocks["release_middle"])

def trial(obs,mode):
    p=f.plan_for(f.PANELS["ice"],obs["key"])
    a,=[x for x in p["events"] if x.get("value")=="ReleaseCage" and x["t"]==obs["release"]]
    # Stop before the action, preserving earlier actions even at the same timestamp.
    c=configure(type("Probe",(f.Base,),dict(trace_motion=True)),"direct-"+mode)
    b=c(dict(p,events=p["events"][:p["events"].index(a)]),False)
    r=b.run(a["t"],[],30)
    if r["errors"]:return dict(error=r["errors"][0])
    name=b.cage_name(tuple(a["pos"]))
    u=b.units.get(name)
    log=r["log"]
    kills=counted(log)
    history=[e for e in log if e["t"]>=100 and (
        (e["event"] in ("capture","cage_heal") and tuple(e["pos"])==tuple(a["pos"])) or
        (e["event"]=="hit" and e.get("target")==name) or
        (e["event"]=="death" and e["name"]==name) or
        e["event"] in ("chain_primary","chain_release","chain_impact","burst","cancel"))]
    state=dict(hp=u["hp"],capacity=u["p"]["block"],caught=sorted(u["caught"])) if u else None
    return dict(state=state,match=bool(u and u["hp"]==obs["hp"] and u["p"]["block"]==obs["capacity"]),
                count=len(kills),kill=kills[14] if len(kills)>=15 else None,
                error_f=30*(kills[14]["t"]-obs["kill"][0]) if len(kills)>=15 else None,events=history)

if __name__=="__main__":
    out={}
    for case in CASES:
        obs=observe(case)
        print(obs,flush=True)
        result=out[obs["key"]]=dict(obs=obs)
        for m in MODES:
            x=result[m]=trial(obs,m)
            s=x.get("state")
            print(m,x.get("count"),x.get("error_f"),(s["hp"],s["capacity"]) if s else x.get("error"))
    dump(Path(sys.argv[1]),out)

