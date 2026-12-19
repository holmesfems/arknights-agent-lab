"""Cross-check the writer's Skill event against both local Spine exports."""
from pathlib import Path
import json,sys

KEY="enemy_10167_tjgsfj_2"

def timing(row,anim):
    clips=[a for s in row["spine"] for a in s["animations"]
           if a["name"]==anim or a["name"].endswith("_"+anim)]
    if not clips:raise ValueError("missing skill clip")
    times=set()
    for a in clips:
        frames=[round(30*t,3) for name,t in a["events"] if name=="OnAttack"]
        length=round(30*a["duration"],3)
        if len(frames)!=1 or not 0<frames[0]<=length:raise ValueError("skill timing")
        times.add((frames[0],length))
    if len(times)!=1:raise ValueError("ambiguous skill")
    return times.pop(),sorted({a["name"] for a in clips})

def build(cn,jp):
    row=cn["actors"][KEY]
    logic=[x["fields"] for x in row["logic"] if x["path"].endswith("/Skills/write")]
    keys={x["_animKey"] for x in logic if x.get("_waitForAttackEvent")}
    if len(keys)!=1 or not any(x.get("_recalculatePlaybackSpeed")==0 for x in logic):
        raise ValueError("check Skill binding and playback")
    key=keys.pop()
    (event,length),clips=timing(row,key)
    if timing(jp["actors"][KEY],key)!=((event,length),clips):raise ValueError("versions differ")
    for name in clips:
        baked=[x["frames"] for x in row["events"] if x["animation"]==name and x["event"]=="OnAttack"]
        if baked!=[event]:raise ValueError((name,baked))
    return dict(actor=KEY,versions=[s["version"] for s in (cn,jp)],animations=clips,
                hz=30,event=event,length=length)

if __name__=="__main__":
    result=build(*(json.loads(Path(x).read_text("utf8")) for x in sys.argv[1:3]))
    Path(sys.argv[3]).write_text(json.dumps(result,indent=1)+"\n","utf8")
    print(result)
