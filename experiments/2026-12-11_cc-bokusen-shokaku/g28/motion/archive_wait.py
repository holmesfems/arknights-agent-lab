"""Secondary analysis with logged skill-ready waits, same input plans and parameters."""
import sys
sys.path.insert(0,"g28/motion")
from archive_g3 import read,run,dump,Path,MODES,ROOT
from ready_replay import convert
import json

def trial(name,row,mode):
    folder=ROOT/name
    rows=[json.loads(line) for line in (folder/"index.jsonl").read_text("utf-8-sig").splitlines()]
    steps=read(folder/"plan.json")["steps"]
    limit=row["end"]
    timings=[x for x in rows if not x.get("error") and x["game_t"]<=limit]
    p=convert(row["plan"],timings,steps,"not_before")
    out=run(dict(row,plan=p),mode)
    return out

if __name__=="__main__":
    mode=sys.argv[1]
    if mode not in MODES:raise ValueError(mode)
    data=read(Path(sys.argv[2]))
    cases={k:trial(k,r,mode) for k,r in data.items() if "plan" in r}
    dump(Path(sys.argv[3]),cases)


