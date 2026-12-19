"""Measure pose-to-contact durations. Never use kills or predicted starts for fitting."""
import sys
from pathlib import Path
from statistics import median
import json
sys.path.insert(0,"g28/motion")
from viewer import panel,f
from motion_clock import recording

def fit(samples):
    groups={}
    for x in samples:
        if x["calibration"]:
            groups.setdefault(x["type"],{}).setdefault(x["action"],[]).append(x["frames"])
    return {"source":"hostile_marks.json","hz":30,"profiles":{
        name:{action:round(median(values)) for action,values in moves.items()}
        for name,moves in groups.items()}}

def read():
    samples=json.loads(Path(__file__).with_name("hostile_marks.json").read_text("utf8"))["samples"]
    clocks={k:{i:t for t,i,_ in recording(panel,k)} for k in {s["film"] for s in samples}}
    for x in samples:
        times=clocks[x["film"]]
        a,b=x["onset"],x["contact"]
        if any(i not in times or not (panel.OUT/x["film"]/f"{i}.jpg").exists() for i in range(a,b+1)):
            raise ValueError(("missing",x))
        x["frames"]=round(30*(times[b]-times[a]),4)
        if abs(x["frames"]-(b-a))>.5:raise ValueError(("speed",x))
    return samples

if __name__=="__main__":
    samples=read()
    profile=fit(samples)
    print(profile)
    for x in samples:
        print(x["film"],x["onset"],x["frames"],x["calibration"])
    Path(sys.argv[1]).write_text(json.dumps(profile,ensure_ascii=False,indent=1)+"\n","utf8")

