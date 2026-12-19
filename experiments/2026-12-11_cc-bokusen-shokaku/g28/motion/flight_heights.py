"""Extract positive root prefab heights. Zero is not evidence of flight altitude."""
import json
import sys
from pathlib import Path

def build(data):
    heights = {}
    for key,row in data["actors"].items():
        if not key.startswith("enemy_"):
            continue
        values = {p["fields"]["_height"] for p in row["logic"]
                  if p["path"] == key and "_height" in p["fields"]}
        if len(values) > 1:
            raise ValueError(key)
        if values and min(values) > 0:
            heights[key] = round(min(values),6)
    return dict(source=data["package"], version=data["version"], heights=heights)

if __name__ == "__main__":
    d = build(json.loads(Path(sys.argv[1]).read_text("utf8")))
    Path(sys.argv[2]).write_text(json.dumps(d,indent=1,sort_keys=True)+"\n","utf8")
    print(d)

