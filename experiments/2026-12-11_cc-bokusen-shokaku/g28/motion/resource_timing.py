"""Build a compact runtime table from matching prefab, baked and Spine data."""
import json,sys
from pathlib import Path

def profile(row):
    logic=[d["fields"] for d in row["logic"] if d["path"].split("/")[-1] in ("Attack","Combat")
           and d["fields"].get("_waitForAttackEvent") and d["fields"].get("_animKey")]
    if not logic:return None
    names={q["_animKey"] for q in logic}
    def matches(anim):
        return any(anim==k or anim.startswith(k+"_") or anim.endswith("_"+k) for k in names)
    events=[e for e in row["events"] if e["event"]=="OnAttack" and matches(e["animation"])]
    clips=[a for s in row["spine"] for a in s["animations"] if matches(a["name"])]
    if not events or not clips:return None
    times=set()
    for a in clips:
        frames=[round(t*30,3) for name,t in a["events"] if name=="OnAttack"]
        if not frames:continue
        baked=[e["frames"] for e in events if e["animation"]==a["name"]]
        if len(frames)!=1 or frames!=baked:raise ValueError((row["name"],frames,baked))
        times.add((frames[0],round(30*a["duration"],3)))
    if len(times)!=1:raise ValueError((row["name"],times))
    event,length=times.pop()
    if not 0<=event<=length or length<=0:raise ValueError(row["name"])
    if any(q["_maxAnimScale"]!=1 for q in logic):raise ValueError("unsupported scale")
    return dict(event=event,length=length,animations=sorted({e["animation"] for e in events}))

def build(data):
    out={}
    for key,row in data["actors"].items():
        if key.startswith("enemy_"):
            timing=profile(row)
            if timing:out[key]=timing
    return dict(source=data["package"],version=data["version"],hz=30,enemies=out)

if __name__=="__main__":
    result=build(json.loads(Path(sys.argv[1]).read_text("utf8")))
    Path(sys.argv[2]).write_text(json.dumps(result,ensure_ascii=False,indent=1,sort_keys=True)+"\n","utf8")
    print(result)

