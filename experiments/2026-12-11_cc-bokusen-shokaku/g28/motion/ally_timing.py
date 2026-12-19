"""Collect single releases confirmed by both baked orientations and both skeletons."""
import json
import sys
from pathlib import Path

def clips(row):
    if len(row["spine"]) != 2:
        return {}
    variants = []
    for skeleton in row["spine"]:
        index = {}
        for a in skeleton["animations"]:
            times = [round(30*t, 3) for n,t in a["events"] if n == "OnAttack"]
            if len(times) == 1:
                index[a["name"]] = (times[0], round(30*a["duration"], 3))
        variants.append(index)
    result = {}
    for key, pair in variants[0].items():
        if variants[1].get(key) != pair or not 0 <= pair[0] <= pair[1] or pair[1] <= 0:
            continue
        events = [e for e in row["events"] if e["event"] == "OnAttack" and e["animation"] == key]
        if all([e["frames"] for e in events if e["mode"] == mode] == [pair[0]]
               for mode in ("Front", "Back")):
            result[key] = dict(event=pair[0], length=pair[1])
    return result

def build(data):
    return dict(source=data["package"], version=data["version"], hz=30,
                allies={k:clips(row) for k,row in data["actors"].items() if k.startswith("char_")})

if __name__ == "__main__":
    d = build(json.loads(Path(sys.argv[1]).read_text("utf8")))
    Path(sys.argv[2]).write_text(json.dumps(d,indent=1,sort_keys=True)+"\n","utf8")
    print({k:list(v) for k,v in d["allies"].items()})

