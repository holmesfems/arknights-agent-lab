"""Claude's own placement variants on top of water8 (23/57), compared with the lab.
python -X utf8 review_out/review_plans.py
"""
import copy, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE)); os.chdir(HERE)
from lab import load, snapshot, coverage, rank
from lab_routes import Tracks
from lab_team import timeline

base = load("water8")
OUT = {}


def edit(plan, name, **kw):
    q = copy.deepcopy(plan)
    for e in q["events"]:
        if e["op"] == "deploy" and e["name"] == name and e["t"] >= kw.pop("after", 0):
            e.update({k: v for k, v in kw.items()})
    return q


# events overview of water8
OUT["water8_events"] = [(e["t"], e["op"], e.get("name"), e.get("pos"), e.get("facing"), e.get("slot")) for e in base["events"] if e["op"] != "anchor"]

plans = {
    "water8": base,
    # A: Mantra one tile down so S3 covers the (3,1)-(3,3) float lane and row 3
    "A_mantra_5_2_up": edit(base, "マントラ", pos=[5, 2], facing="up"),
    # B: Ines (late) facing right to pre-empt the upper-right fish ID34
    "B_ines_right": edit(base, "イネス", facing="right", after=150),
    # C: Tragodia moved to (5,2) facing up (top-3 of rank for 140-160)
    "C_trago_5_2_up": edit(base, "トラゴーディア", pos=[5, 2], facing="up"),
    # D: A + B combined
    "D_B_plus_C": edit(edit(base, "トラゴーディア", pos=[5, 2], facing="up"), "イネス", facing="right", after=150),
}
# add the sealed30 swim hypothesis to every plan so fish ID30 floats at (3,1)
for k, p in plans.items():
    p["swims"] = [dict(id=30, occupied=[[5, 3], [3, 1]])]

windows = [(0, 60), (60, 120), (120, 155.05), (150, 164)]
res = {}
for k, p in plans.items():
    tr = Tracks(p)
    ids = list(tr.events)
    tl = timeline(p, 155.05)
    row = {"errors": tl["errors"]}
    for a, b in windows:
        c = coverage(p, a, b, tr, ids)
        row[f"{a}-{b}"] = dict(union=c["union"], overlap=c["overlap"], pair=c["elemental_pair"])
    c = coverage(p, 150, 164, tr, [30, 34])
    row["id30_34"] = {n: v for n, v in c["seconds"].items()}
    row["id30_34_union"] = c["union"]
    res[k] = row
OUT["compare"] = res

# conditional DP feasibility: drop anchors and let the ledger pay by itself
cond = copy.deepcopy(base)
cond["mode"] = "conditional"
cond["events"] = [e for e in cond["events"] if e["op"] != "anchor"]
tl = timeline(cond, 155.05)
OUT["water8_without_anchors"] = dict(dp=tl["dp"], errors=tl["errors"], last=tl["history"][-3:])

# sensitivity: total in-range enemy seconds ignores kills -> check 'alive' count at 150
s = snapshot(base, 150, Tracks(base), list(Tracks(base).events))
OUT["alive_assumed_at_150"] = len(s["enemies"])

json.dump(OUT, open(HERE / "review_out" / "review_plans.json", "w", encoding="utf8"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(OUT, ensure_ascii=False, indent=1, default=str)[:9000])
