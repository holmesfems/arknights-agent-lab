"""Move draft steps into steps (appended in draft order), with optional field overrides.

python promote_steps.py run.json ID [ID ...] [--set ID.field=JSON ...]
"""
import argparse
import json

ap = argparse.ArgumentParser()
ap.add_argument("run")
ap.add_argument("ids", nargs="+")
ap.add_argument("--set", action="append", default=[])
a = ap.parse_args()

with open(a.run, encoding="utf-8") as f:
    d = json.load(f)
over = {}
for s in a.set:
    key, val = s.split("=", 1)
    sid, field = key.rsplit(".", 1)
    over.setdefault(sid, {})[field] = json.loads(val)
moved = [s for s in d["draft_steps"] if s["id"] in a.ids]
missing = set(a.ids) - {s["id"] for s in moved}
if missing:
    raise SystemExit(f"not in draft_steps: {sorted(missing)}")
for s in moved:
    for k, v in over.get(s["id"], {}).items():
        if v is None:
            s.pop(k, None)
        else:
            s[k] = v
d["draft_steps"] = [s for s in d["draft_steps"] if s["id"] not in a.ids]
d["steps"].extend(moved)
text = json.dumps(d, ensure_ascii=False, indent=2)
# keep one step per line like the hand-written file
lines = []
for key in ("steps", "draft_steps"):
    pass
with open(a.run, "w", encoding="utf-8") as f:
    f.write("{\n")
    items = list(d.items())
    for i, (k, v) in enumerate(items):
        end = "," if i < len(items) - 1 else ""
        if isinstance(v, list) and v and isinstance(v[0], dict):
            f.write(f'  {json.dumps(k)}: [\n')
            f.write(",\n".join("    " + json.dumps(s, ensure_ascii=False) for s in v))
            f.write(f"\n  ]{end}\n")
        else:
            f.write(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}{end}\n")
    f.write("}\n")
print("moved:", [s["id"] for s in moved])
