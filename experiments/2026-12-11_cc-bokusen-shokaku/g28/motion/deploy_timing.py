"""Extract Start duration and event frames. No inferred immunity in the table."""
import json,sys
from pathlib import Path

def build(data):
    out={}
    for k,r in data["actors"].items():
        if not k.startswith("char_"):continue
        clips=[]
        for s in r["spine"]:
            a,=[a for a in s["animations"] if a["name"]=="Start"]
            clips.append(dict(length=round(30*a["duration"],3),
                              events={n.lower():round(30*t,3) for n,t in a["events"]}))
        if len(clips)!=2 or clips[0]!=clips[1]:raise ValueError(k)
        baked={a["mode"]:round(a["frames"],3) for a in r["events"]
               if a["animation"]=="Start" and a["event"].lower()=="onstart"}
        start=clips[0]["events"].get("onstart")
        if baked and baked!={"Front":start,"Back":start}:raise ValueError((k,baked))
        out[k]=dict(**clips[0],verified_baked=bool(baked))
    if not out:raise ValueError("no operators")
    return dict(source=data["package"],version=data["version"],hz=30,clips=out)

if __name__=="__main__":
    out=build(json.loads(Path(sys.argv[1]).read_text("utf8")))
    Path(sys.argv[2]).write_text(json.dumps(out,sort_keys=True,indent=1)+"\n","utf8")
