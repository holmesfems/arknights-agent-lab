"""Export transition lengths which agree across paired operator skeletons."""
import json,sys
from pathlib import Path

def build(data):
    out={}
    for k,row in data["actors"].items():
        if not k.startswith("char_") or len(row["spine"])!=2:continue
        a,b=[{x["name"]:round(x["duration"]*30,3) for x in s["animations"]
              if x["name"].endswith(("_Begin","_End"))} for s in row["spine"]]
        out[k]={n:length for n,length in a.items() if length>0 and b.get(n)==length}
    return dict(source=data["package"],version=data["version"],hz=30,clips=out)

if __name__=="__main__":
    out=build(json.loads(Path(sys.argv[1]).read_text("utf8")))
    Path(sys.argv[2]).write_text(json.dumps(out,sort_keys=True,indent=1)+"\n","utf8")

