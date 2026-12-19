"""Check the summoned soldier's Start clip in offline MuMu metadata."""
import json,sys
from pathlib import Path

KEY="enemy_10164_tjgxb"

def build(cn,jp):
    times=[]
    for export in (cn,jp):
        row=export["actors"][KEY]
        clips=[a for s in row["spine"] for a in s["animations"] if a["name"]=="Start"]
        if not clips:raise ValueError("missing Start")
        for a in clips:
            events=[round(t*30,3) for name,t in a["events"] if name=="OnStart"]
            duration=round(a["duration"]*30,3)
            if len(events)!=1 or not 0<=events[0]<=duration:raise ValueError("invalid Start")
            times.append((events[0],duration))
    if len(set(times))!=1:raise ValueError("Start mismatch")
    event,length=times[0]
    baked=[e["frames"] for e in cn["actors"][KEY]["events"]
           if e["animation"]=="Start" and e["event"]=="OnStart"]
    if baked!=[event]:raise ValueError("OnStart mismatch")
    return dict(actor=KEY,versions=[d["version"] for d in (cn,jp)],hz=30,event=event,length=length)

if __name__=="__main__":
    result=build(*(json.loads(Path(x).read_text("utf8")) for x in sys.argv[1:3]))
    Path(sys.argv[3]).write_text(json.dumps(result,indent=1)+"\n","utf8")
    print(result)
